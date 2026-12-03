from typing import Annotated

from pydantic import Field

from fastapi import APIRouter

from app.db import connect
from app.katalog.api import get_product
from app.web import Body

router = APIRouter()


class StockBody(Body):
    quantity: Annotated[int, Field(ge=0, le=2**63 - 1)]


@router.put("/stock/{product_id}")
def set_stock(product_id: int, body: StockBody):
    with connect(write=True) as db:
        get_product(db, product_id)
        db.execute(
            """
            INSERT INTO stock_levels (product_id, quantity) VALUES (?, ?)
            ON CONFLICT(product_id) DO UPDATE SET quantity = excluded.quantity
            """,
            (product_id, body.quantity),
        )
        return {"product_id": product_id, "quantity": body.quantity}


@router.get("/stock/{product_id}")
def get_stock(product_id: int):
    with connect() as db:
        get_product(db, product_id)
        stock = db.execute(
            "SELECT quantity FROM stock_levels WHERE product_id = ?",
            (product_id,),
        ).fetchone()
        return {"product_id": product_id, "quantity": stock["quantity"] if stock else 0}
