import sqlite3

from app.web import ApiError


def availability(db: sqlite3.Connection, product_id: int) -> int:
    stock = db.execute(
        "SELECT quantity FROM stock_levels WHERE product_id = ?",
        (product_id,),
    ).fetchone()
    return stock["quantity"] if stock is not None else 0


def reserve(db: sqlite3.Connection, product_id: int, quantity: int) -> None:
    """Take stock inside the caller's order transaction."""
    update = db.execute(
        """
        UPDATE stock_levels SET quantity = quantity - ?
        WHERE product_id = ? AND quantity >= ?
        """,
        (quantity, product_id, quantity),
    )
    if update.rowcount == 0:
        raise ApiError(409, "out_of_stock")
