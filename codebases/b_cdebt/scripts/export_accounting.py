"""Write the accounting CSV to stdout."""

import csv
import io
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

DATABASE = Path(__file__).resolve().parents[1] / "data" / "shop.sqlite3"


def main() -> None:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("reference", "amount_cents", "currency", "booked_at"))
    with closing(sqlite3.connect(DATABASE)) as db:
        writer.writerows(db.execute(
            """
            SELECT reference, amount_cents, currency, booked_at
            FROM accounting_entries ORDER BY booked_at, reference
            """
        ))
    sys.stdout.buffer.write(output.getvalue().encode("utf-8"))


if __name__ == "__main__":
    main()
