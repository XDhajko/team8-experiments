from fastapi import APIRouter
from fastapi.responses import Response

from app.db import connect

from .export import export
from .formatters import CsvFormatter

router = APIRouter()


@router.get("/accounting/entries")
def list_entries():
    with connect() as db:
        return [dict(row) for row in db.execute(
            "SELECT id, reference, amount_cents, currency, booked_at FROM accounting_entries ORDER BY id"
        )]


@router.get("/accounting/export")
def export_entries():
    formatter = CsvFormatter()
    return Response(content=export(formatter), media_type=formatter.media_type)
