import sqlite3

from app.web import ApiError


def reference(order_id: int) -> str:
    return f"ORD-{order_id:06d}"


def get_order_summary(db: sqlite3.Connection, order_id: int) -> sqlite3.Row:
    order = db.execute(
        """
        SELECT id, customer_id, status, total_cents, currency, created_at
        FROM orders WHERE id = ?
        """,
        (order_id,),
    ).fetchone()
    if order is None:
        raise ApiError(404, "order_not_found")
    return order


def mark_paid(db: sqlite3.Connection, order_id: int) -> None:
    db.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,))
