import hashlib
import os
from itertools import count

import httpx
import pytest


class Shop:
    def __init__(self, client, prefix):
        self.client = client
        self.prefix = prefix
        self.sequence = count()

    def name(self):
        return f"{self.prefix}-{next(self.sequence)}"

    def request(self, method, path, status, **kwargs):
        response = self.client.request(method, path, **kwargs)
        assert response.status_code == status, (method, path, response.status_code, response.text)
        return response

    def get(self, path, **params):
        return self.request("GET", path, 200, params=params).json()

    def post(self, path, expected=201, **body):
        return self.request("POST", path, expected, json=body).json()

    def put(self, path, **body):
        return self.request("PUT", path, 200, json=body).json()

    def error(self, verb, path, expected, expected_code, **body):
        assert self.request(verb, path, expected, json=body or None).json() == {"error": expected_code}

    def product(self, price=123, stock=None, name=None):
        product = self.post("/products", name=name or self.name(), price_cents=price, currency="EUR")
        if stock is not None:
            self.put(f"/stock/{product['id']}", quantity=stock)
        return product["id"]

    def customer(self, **fields):
        name = self.name()
        local = "c" + hashlib.sha256(name.encode()).hexdigest()[:16]  # valid length whatever the test name
        return self.post("/customers", name=name, email=f"{local}@example.test", **fields)

    def order(self, *items, customer=None, **fields):
        if customer is None and "guest" not in fields:
            customer = self.customer()["id"]
        if customer is not None:
            fields["customer_id"] = customer
        return self.post("/orders", items=[
            {"product_id": product, "quantity": quantity} for product, quantity in items
        ], **fields)

    def pay(self, order):
        return self.post(f"/orders/{order['id']}/payments", method="card",
                         card_number="4242424242424242")

    def transfer(self, order):
        return self.post(f"/orders/{order['id']}/payments", method="bank_transfer")

    def confirm(self, payment):
        return self.post("/bank-transfers/confirm", 200,
                         transfer_reference=payment["transfer_reference"])

    def entries(self, order):
        return [entry for entry in self.get("/accounting/entries")
                if entry["reference"] == order["reference"]]

    def advance(self, minutes):
        return self.post("/test/advance-clock", 200, minutes=minutes)


@pytest.fixture
def shop(request):
    with httpx.Client(base_url=os.environ["BASE_URL"], timeout=8, trust_env=False) as client:
        yield Shop(client, f"{request.node.module.__name__}-{request.node.name}")
