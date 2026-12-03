from typing import Annotated

from pydantic import Field

from app.web import Body, PositiveInt


class CustomerBody(Body):
    name: str
    email: str


class ItemBody(Body):
    product_id: PositiveInt
    quantity: PositiveInt


class OrderBody(Body):
    customer_id: PositiveInt
    items: Annotated[list[ItemBody], Field(min_length=1)]
