import sqlite3


def record_entry(
    db: sqlite3.Connection,
    *,
    reference: str,
    amount_cents: int,
    currency: str,
    booked_at: str,
) -> None:
    db.execute(
        """
        INSERT INTO accounting_entries (reference, amount_cents, currency, booked_at)
        VALUES (?, ?, ?, ?)
        """,
        (reference, amount_cents, currency, booked_at),
    )
