import sqlite3

from app.web import ApiError


def get_product(db: sqlite3.Connection, product_id: int) -> dict:
    product = db.execute(
        "SELECT id, name, price_cents, currency FROM products WHERE id = ?",
        (product_id,),
    ).fetchone()
    if product is None:
        raise ApiError(404, "product_not_found")
    return dict(product)
