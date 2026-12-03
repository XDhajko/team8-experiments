from fastapi import APIRouter

from app.db import connect

from . import repository
from .api import get_order_summary, reference
from .models import CustomerBody, OrderBody
from .placement import place_order

router = APIRouter()


@router.post("/customers", status_code=201)
def create_customer(body: CustomerBody):
    with connect(write=True) as db:
        return repository.insert_customer(db, body.name, body.email)


@router.get("/customers/{id}")
def get_customer(id: int):
    with connect() as db:
        return repository.get_customer(db, id)


@router.post("/orders", status_code=201)
def create_order(body: OrderBody):
    with connect(write=True) as db:
        return place_order(db, customer_id=body.customer_id, requested_items=body.items)


@router.get("/orders/{id}")
def get_order(id: int):
    with connect() as db:
        order = get_order_summary(db, id)
        items = repository.list_order_items(db, id)
        return {**order, "reference": reference(id), "items": items}
