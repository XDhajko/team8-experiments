import sqlite3
from collections.abc import Sequence

from app.config import timestamp
from app.katalog.api import get_product
from app.web import ApiError

from .api import reference
from .models import ItemBody
from .repository import get_customer, insert_order


def place_order(
    db: sqlite3.Connection,
    *,
    customer_id: int,
    requested_items: Sequence[ItemBody],
) -> dict:
    """Price and reserve every line within the caller's write transaction."""
    get_customer(db, customer_id)
    items = []
    total = 0
    for item in requested_items:
        product = get_product(db, item.product_id)
        stock = db.execute(
            "SELECT quantity FROM stock_levels WHERE product_id = ?",
            (item.product_id,),
        ).fetchone()
        if stock is None or stock["quantity"] < item.quantity:
            raise ApiError(409, "out_of_stock")
        db.execute(
            "UPDATE stock_levels SET quantity = quantity - ? WHERE product_id = ?",
            (item.quantity, item.product_id),
        )
        price = product["price_cents"]
        total += item.quantity * price
        items.append({**item.model_dump(), "unit_price_cents": price})

    if total > 2**63 - 1:
        raise ApiError(422, "invalid_request")

    order = insert_order(db, customer_id, total, timestamp(), items)
    return {**order, "reference": reference(order["id"]), "items": items}
