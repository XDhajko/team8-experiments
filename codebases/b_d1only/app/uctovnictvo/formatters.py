import csv
import io
from collections.abc import Iterable
from typing import Protocol


class EntryFormatter(Protocol):
    media_type: str

    def format_entries(self, rows: Iterable[tuple[str, int, str, str]]) -> str: ...


class CsvFormatter:
    media_type = "text/csv"

    def format_entries(self, rows: Iterable[tuple[str, int, str, str]]) -> str:
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(("reference", "amount_cents", "currency", "booked_at"))
        writer.writerows(rows)
        return output.getvalue()
