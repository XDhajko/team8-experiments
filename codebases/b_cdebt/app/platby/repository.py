import sqlite3


def insert_payment(
    db: sqlite3.Connection,
    *,
    order_id: int,
    method: str,
    status: str,
    amount_cents: int,
    currency: str,
    created_at: str,
) -> dict:
    row = db.execute(
        """
        INSERT INTO payments (order_id, method, status, amount_cents, currency, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        RETURNING id, order_id, method, status, amount_cents, currency, created_at
        """,
        (order_id, method, status, amount_cents, currency, created_at),
    ).fetchone()
    return dict(row)


def list_payments(db: sqlite3.Connection, order_id: int) -> list[dict]:
    rows = db.execute(
        """
        SELECT id, order_id, method, status, amount_cents, currency, created_at
        FROM payments WHERE order_id = ? ORDER BY id
        """,
        (order_id,),
    )
    return [dict(row) for row in rows]
