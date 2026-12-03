from app.db import connect

from .formatters import EntryFormatter


def export(formatter: EntryFormatter) -> str:
    with connect() as db:
        rows = db.execute(
            """
            SELECT reference, amount_cents, currency, booked_at
            FROM accounting_entries ORDER BY booked_at, reference
            """
        )
        return formatter.format_entries(tuple(row) for row in rows)
