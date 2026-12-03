import sqlite3

from app.web import ApiError


def insert_customer(db: sqlite3.Connection, name: str, email: str) -> dict:
    customer = db.execute(
        """
        INSERT INTO customers (name, email) VALUES (?, ?)
        ON CONFLICT(email) DO NOTHING RETURNING id, name, email
        """,
        (name, email),
    ).fetchone()
    if customer is None:
        raise ApiError(409, "email_taken")
    return dict(customer)


def get_customer(db: sqlite3.Connection, customer_id: int) -> dict:
    customer = db.execute(
        "SELECT id, name, email FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()
    if customer is None:
        raise ApiError(404, "customer_not_found")
    return dict(customer)


def insert_order(
    db: sqlite3.Connection,
    customer_id: int,
    total_cents: int,
    created_at: str,
    items: list[dict],
) -> sqlite3.Row:
    order = db.execute(
        """
        INSERT INTO orders (customer_id, status, total_cents, currency, created_at)
        VALUES (?, 'pending_payment', ?, 'EUR', ?)
        RETURNING id, customer_id, status, total_cents, currency, created_at
        """,
        (customer_id, total_cents, created_at),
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
    return order


def list_order_items(db: sqlite3.Connection, order_id: int) -> list[dict]:
    rows = db.execute(
        """
        SELECT product_id, quantity, unit_price_cents
        FROM order_items WHERE order_id = ? ORDER BY id
        """,
        (order_id,),
    )
    return [dict(row) for row in rows]
