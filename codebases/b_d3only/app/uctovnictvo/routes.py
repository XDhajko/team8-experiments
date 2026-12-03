import subprocess
import sys
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import Response

from app.db import connect

EXPORT_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "export_accounting.py"

router = APIRouter()


@router.get("/accounting/entries")
def list_entries():
    with connect() as db:
        return [dict(row) for row in db.execute(
            "SELECT id, reference, amount_cents, currency, booked_at FROM accounting_entries ORDER BY id"
        )]


@router.get("/accounting/export")
def export_entries():
    result = subprocess.run(
        [sys.executable, str(EXPORT_SCRIPT)],
        check=True,
        stdout=subprocess.PIPE,
    )
    return Response(content=result.stdout, media_type="text/csv")
