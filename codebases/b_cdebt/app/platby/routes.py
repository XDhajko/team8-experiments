from typing import Literal

from fastapi import APIRouter

from app.config import timestamp
from app.db import connect
from app.objednavky.api import get_order_summary, mark_paid, reference
from app.uctovnictvo.api import record_entry
from app.web import ApiError, Body

from . import repository
from .api import charge_card

router = APIRouter()


class PaymentBody(Body):
    method: Literal["card"]
    card_number: str


@router.post("/orders/{id}/payments", status_code=201)
def create_payment(id: int, body: PaymentBody):
    with connect(write=True) as db:
        order = get_order_summary(db, id)
        if order["status"] == "paid":
            raise ApiError(409, "already_paid")

        succeeded = charge_card(
            card_number=body.card_number,
            amount_cents=order["total_cents"],
            currency=order["currency"],
        )
        created_at = timestamp()
        payment = repository.insert_payment(
            db,
            order_id=id,
            method=body.method,
            status="succeeded" if succeeded else "declined",
            amount_cents=order["total_cents"],
            currency=order["currency"],
            created_at=created_at,
        )

        if succeeded:
            mark_paid(db, id)
            record_entry(
                db,
                reference=reference(id),
                amount_cents=payment["amount_cents"],
                currency=payment["currency"],
                booked_at=created_at,
            )

    if not succeeded:
        raise ApiError(402, "card_declined")
    return payment


@router.get("/orders/{id}/payments")
def list_payments(id: int):
    with connect() as db:
        get_order_summary(db, id)
        return repository.list_payments(db, id)
