import csv
import io
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from .db import connect

app = FastAPI()
PositiveInt = Annotated[int, Field(gt=0, le=2**63 - 1)]


class Body(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class ProductBody(Body):
    name: str
    price_cents: PositiveInt
    currency: Literal["EUR"]


class StockBody(Body):
    quantity: Annotated[int, Field(ge=0, le=2**63 - 1)]


class CustomerBody(Body):
    name: str
    email: str


class ItemBody(Body):
    product_id: PositiveInt
    quantity: PositiveInt


class OrderBody(Body):
    customer_id: PositiveInt
    items: Annotated[list[ItemBody], Field(min_length=1)]


class PaymentBody(Body):
    method: Literal["card"]
    card_number: str


class ApiError(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code


@app.exception_handler(ApiError)
async def api_error(request: Request, error: ApiError):
    return JSONResponse({"error": error.code}, status_code=error.status)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, error: RequestValidationError):
    return JSONResponse({"error": "invalid_request"}, status_code=422)


def timestamp():
    return datetime.now(UTC).isoformat(timespec="microseconds")


def reference(order_id):
    return f"ORD-{order_id:06d}"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/products", status_code=201)
def create_product(body: ProductBody):
    with connect(write=True) as db:
        cursor = db.execute(
            "INSERT INTO products (name, price_cents, currency) VALUES (?, ?, ?)",
            (body.name, body.price_cents, body.currency),
        )
        return {"id": cursor.lastrowid, **body.model_dump()}


@app.get("/products")
def list_products():
    with connect() as db:
        return [dict(row) for row in db.execute(
            "SELECT id, name, price_cents, currency FROM products ORDER BY id"
        )]


@app.get("/products/{id}")
def get_product(id: int):
    with connect() as db:
        product = db.execute(
            "SELECT id, name, price_cents, currency FROM products WHERE id = ?", (id,)
        ).fetchone()
        if product is None:
            raise ApiError(404, "product_not_found")
        return dict(product)


@app.put("/stock/{product_id}")
def set_stock(product_id: int, body: StockBody):
    with connect(write=True) as db:
        if db.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone() is None:
            raise ApiError(404, "product_not_found")
        db.execute(
            """
            INSERT INTO stock_levels (product_id, quantity) VALUES (?, ?)
            ON CONFLICT(product_id) DO UPDATE SET quantity = excluded.quantity
            """,
            (product_id, body.quantity),
        )
        return {"product_id": product_id, "quantity": body.quantity}


@app.get("/stock/{product_id}")
def get_stock(product_id: int):
    with connect() as db:
        stock = db.execute(
            """
            SELECT products.id AS product_id, COALESCE(stock_levels.quantity, 0) AS quantity
            FROM products LEFT JOIN stock_levels ON stock_levels.product_id = products.id
            WHERE products.id = ?
            """,
            (product_id,),
        ).fetchone()
        if stock is None:
            raise ApiError(404, "product_not_found")
        return dict(stock)


@app.post("/customers", status_code=201)
def create_customer(body: CustomerBody):
    with connect(write=True) as db:
        customer = db.execute(
            """
            INSERT INTO customers (name, email) VALUES (?, ?)
            ON CONFLICT(email) DO NOTHING RETURNING id, name, email
            """,
            (body.name, body.email),
        ).fetchone()
        if customer is None:
            raise ApiError(409, "email_taken")
        return dict(customer)


@app.get("/customers/{id}")
def get_customer(id: int):
    with connect() as db:
        customer = db.execute(
            "SELECT id, name, email FROM customers WHERE id = ?", (id,)
        ).fetchone()
        if customer is None:
            raise ApiError(404, "customer_not_found")
        return dict(customer)


@app.post("/orders", status_code=201)
def create_order(body: OrderBody):
    with connect(write=True) as db:
        if db.execute("SELECT id FROM customers WHERE id = ?", (body.customer_id,)).fetchone() is None:
            raise ApiError(404, "customer_not_found")

        items = []
        total = 0
        for item in body.items:
            product = db.execute(
                "SELECT price_cents FROM products WHERE id = ?", (item.product_id,)
            ).fetchone()
            if product is None:
                raise ApiError(404, "product_not_found")
            update = db.execute(
                """
                UPDATE stock_levels SET quantity = quantity - ?
                WHERE product_id = ? AND quantity >= ?
                """,
                (item.quantity, item.product_id, item.quantity),
            )
            if update.rowcount == 0:
                raise ApiError(409, "out_of_stock")
            price = product["price_cents"]
            total += item.quantity * price
            items.append({**item.model_dump(), "unit_price_cents": price})

        if total > 2**63 - 1:
            raise ApiError(422, "invalid_request")
        order = db.execute(
            """
            INSERT INTO orders (customer_id, status, total_cents, currency, created_at)
            VALUES (?, 'pending_payment', ?, 'EUR', ?)
            RETURNING id, customer_id, status, total_cents, currency, created_at
            """,
            (body.customer_id, total, timestamp()),
        ).fetchone()
        db.executemany(
            """
            INSERT INTO order_items (order_id, product_id, quantity, unit_price_cents)
            VALUES (?, ?, ?, ?)
            """,
            [
                (order["id"], item["product_id"], item["quantity"], item["unit_price_cents"])
                for item in items
            ],
        )
        return {**order, "reference": reference(order["id"]), "items": items}


@app.get("/orders/{id}")
def get_order(id: int):
    with connect() as db:
        order = db.execute(
            "SELECT id, customer_id, status, total_cents, currency, created_at FROM orders WHERE id = ?",
            (id,),
        ).fetchone()
        if order is None:
            raise ApiError(404, "order_not_found")
        items = [dict(row) for row in db.execute(
            "SELECT product_id, quantity, unit_price_cents FROM order_items WHERE order_id = ? ORDER BY id",
            (id,),
        )]
        return {**order, "reference": reference(id), "items": items}


@app.post("/orders/{id}/payments", status_code=201)
def create_payment(id: int, body: PaymentBody):
    with connect(write=True) as db:
        order = db.execute(
            "SELECT status, total_cents, currency FROM orders WHERE id = ?", (id,)
        ).fetchone()
        if order is None:
            raise ApiError(404, "order_not_found")
        if order["status"] == "paid":
            raise ApiError(409, "already_paid")

        succeeded = body.card_number == "4242424242424242"
        created_at = timestamp()
        payment = db.execute(
            """
            INSERT INTO payments (order_id, method, status, amount_cents, currency, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            RETURNING id, order_id, method, status, amount_cents, currency, created_at
            """,
            (
                id, body.method, "succeeded" if succeeded else "declined",
                order["total_cents"], order["currency"], created_at,
            ),
        ).fetchone()

        if succeeded:
            db.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (id,))
            db.execute(
                """
                INSERT INTO accounting_entries (reference, amount_cents, currency, booked_at)
                VALUES (?, ?, ?, ?)
                """,
                (reference(id), payment["amount_cents"], payment["currency"], created_at),
            )

    if not succeeded:
        raise ApiError(402, "card_declined")
    return dict(payment)


@app.get("/orders/{id}/payments")
def list_payments(id: int):
    with connect() as db:
        if db.execute("SELECT id FROM orders WHERE id = ?", (id,)).fetchone() is None:
            raise ApiError(404, "order_not_found")
        return [dict(row) for row in db.execute(
            """
            SELECT id, order_id, method, status, amount_cents, currency, created_at
            FROM payments WHERE order_id = ? ORDER BY id
            """,
            (id,),
        )]


@app.get("/accounting/entries")
def list_entries():
    with connect() as db:
        return [dict(row) for row in db.execute(
            "SELECT id, reference, amount_cents, currency, booked_at FROM accounting_entries ORDER BY id"
        )]


@app.get("/accounting/export")
def export_entries():
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("reference", "amount_cents", "currency", "booked_at"))
    with connect() as db:
        writer.writerows(db.execute(
            """
            SELECT reference, amount_cents, currency, booked_at
            FROM accounting_entries ORDER BY booked_at, reference
            """
        ))
    return Response(content=output.getvalue(), media_type="text/csv")
