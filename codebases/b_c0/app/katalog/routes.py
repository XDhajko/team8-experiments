from typing import Literal

from fastapi import APIRouter

from app.db import connect
from app.web import Body, PositiveInt

from . import api

router = APIRouter()


class ProductBody(Body):
    name: str
    price_cents: PositiveInt
    currency: Literal["EUR"]


@router.post("/products", status_code=201)
def create_product(body: ProductBody):
    with connect(write=True) as db:
        cursor = db.execute(
            "INSERT INTO products (name, price_cents, currency) VALUES (?, ?, ?)",
            (body.name, body.price_cents, body.currency),
        )
        return {"id": cursor.lastrowid, **body.model_dump()}


@router.get("/products")
def list_products():
    with connect() as db:
        return [dict(row) for row in db.execute(
            "SELECT id, name, price_cents, currency FROM products ORDER BY id"
        )]


@router.get("/products/{id}")
def get_product(id: int):
    with connect() as db:
        return api.get_product(db, id)
