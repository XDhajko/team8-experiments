import csv
import io
from datetime import datetime, timedelta
from itertools import count

import pytest

CARD = {"method": "card", "card_number": "4242424242424242"}
MISSING = 2**63 - 1
CUSTOMER_NUMBERS = count(1)
PRODUCT = {"name": "Pencil", "price_cents": 125, "currency": "EUR"}


def result(response, status):
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/json"
    return response.json()


def assert_utc(value):
    assert datetime.fromisoformat(value).utcoffset() == timedelta(0)


@pytest.fixture
def product(client):
    return result(client.post("/products", json=PRODUCT), 201)


@pytest.fixture
def customer_data():
    return {"name": "Ada", "email": f"{next(CUSTOMER_NUMBERS)}@example.test"}


@pytest.fixture
def customer(client, customer_data):
    return result(client.post("/customers", json=customer_data), 201)


@pytest.fixture
def order_data(client, customer, product):
    result(client.put(f"/stock/{product['id']}", json={"quantity": 5}), 200)
    return {
        "customer_id": customer["id"],
        "items": [{"product_id": product["id"], "quantity": 2}],
    }


@pytest.fixture
def order(client, order_data):
    return result(client.post("/orders", json=order_data), 201)


@pytest.fixture
def paid_order(client, order):
    payment = result(client.post(f"/orders/{order['id']}/payments", json=CARD), 201)
    return order, payment


def test_health(client):
    assert result(client.get("/health"), 200) == {"status": "ok"}


def test_create_product(client):
    product = result(client.post("/products", json=PRODUCT), 201)
    assert product["id"] > 0
    assert product == {"id": product["id"], **PRODUCT}


def test_list_products(client, product):
    products = result(client.get("/products"), 200)
    assert product in products
    assert [row["id"] for row in products] == sorted(row["id"] for row in products)


def test_get_product(client, product):
    assert result(client.get(f"/products/{product['id']}"), 200) == product


def test_set_stock(client, product):
    path = f"/stock/{product['id']}"
    for quantity in (10, 0):
        assert result(client.put(path, json={"quantity": quantity}), 200) == {
            "product_id": product["id"], "quantity": quantity,
        }


def test_get_stock(client, product):
    path = f"/stock/{product['id']}"
    assert result(client.get(path), 200) == {"product_id": product["id"], "quantity": 0}
    result(client.put(path, json={"quantity": 4}), 200)
    assert result(client.get(path), 200) == {"product_id": product["id"], "quantity": 4}


def test_create_customer(client, customer_data):
    customer = result(client.post("/customers", json=customer_data), 201)
    assert customer["id"] > 0
    assert customer == {"id": customer["id"], **customer_data}


def test_get_customer(client, customer):
    assert result(client.get(f"/customers/{customer['id']}"), 200) == customer


def test_create_order(client, order_data):
    order = result(client.post("/orders", json=order_data), 201)
    item = order_data["items"][0]
    assert order["id"] > 0
    assert_utc(order["created_at"])
    assert order == {
        "id": order["id"], "reference": f"ORD-{order['id']:06d}",
        "customer_id": order_data["customer_id"], "status": "pending_payment",
        "items": [{**item, "unit_price_cents": 125}], "total_cents": 250,
        "currency": "EUR", "created_at": order["created_at"],
    }
    assert result(client.get(f"/stock/{item['product_id']}"), 200)["quantity"] == 3


def test_get_order(client, order):
    assert result(client.get(f"/orders/{order['id']}"), 200) == order


def test_create_payment(client, paid_order):
    order, payment = paid_order
    assert payment["id"] > 0
    assert_utc(payment["created_at"])
    assert payment == {
        "id": payment["id"], "order_id": order["id"], "method": "card",
        "status": "succeeded", "amount_cents": order["total_cents"],
        "currency": "EUR", "created_at": payment["created_at"],
    }
    assert result(client.get(f"/orders/{order['id']}"), 200) == {**order, "status": "paid"}


def test_list_payments(client, paid_order):
    order, payment = paid_order
    assert result(client.get(f"/orders/{order['id']}/payments"), 200) == [payment]


def test_list_entries(client, paid_order):
    order, payment = paid_order
    entries = result(client.get("/accounting/entries"), 200)
    assert [entry["id"] for entry in entries] == sorted(entry["id"] for entry in entries)
    entry, = [entry for entry in entries if entry["reference"] == order["reference"]]
    assert entry["id"] > 0
    assert_utc(entry["booked_at"])
    assert entry == {
        "id": entry["id"], "reference": order["reference"],
        "amount_cents": payment["amount_cents"], "currency": payment["currency"],
        "booked_at": entry["booked_at"],
    }


def test_export(client, paid_order):
    entries = result(client.get("/accounting/entries"), 200)
    order, _ = paid_order
    assert any(entry["reference"] == order["reference"] for entry in entries)
    fields = ["reference", "amount_cents", "currency", "booked_at"]
    expected = io.StringIO(newline="")
    writer = csv.DictWriter(expected, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(sorted(entries, key=lambda row: (row["booked_at"], row["reference"])))
    response = client.get("/accounting/export")
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.content == expected.getvalue().encode("utf-8")


@pytest.mark.parametrize(("method", "path", "body", "error"), [
    ("GET", f"/products/{MISSING}", None, "product_not_found"),
    ("GET", f"/stock/{MISSING}", None, "product_not_found"),
    ("PUT", f"/stock/{MISSING}", {"quantity": 1}, "product_not_found"),
    ("GET", f"/customers/{MISSING}", None, "customer_not_found"),
    ("GET", f"/orders/{MISSING}", None, "order_not_found"),
    ("GET", f"/orders/{MISSING}/payments", None, "order_not_found"),
    ("POST", f"/orders/{MISSING}/payments", CARD, "order_not_found"),
])
def test_missing_resource(client, method, path, body, error):
    assert result(client.request(method, path, json=body), 404) == {"error": error}


@pytest.mark.parametrize(("method", "path", "body"), [
    ("POST", "/products", {**PRODUCT, "price_cents": True}),
    ("POST", "/products", {**PRODUCT, "currency": "USD"}),
    ("PUT", "/stock/1", {"quantity": -1}),
    ("POST", "/customers", {"name": "Ada"}),
    ("POST", "/orders", {"customer_id": 1, "items": []}),
    ("POST", "/orders/1/payments", {**CARD, "method": "transfer"}),
])
def test_invalid_request(client, method, path, body):
    assert result(client.request(method, path, json=body), 422) == {"error": "invalid_request"}


def test_invalid_json(client):
    response = client.post("/products", content="{", headers={"Content-Type": "application/json"})
    assert result(response, 422) == {"error": "invalid_request"}


def test_duplicate_email(client, customer):
    body = {"name": "Other", "email": customer["email"]}
    assert result(client.post("/customers", json=body), 409) == {"error": "email_taken"}


def test_order_requires_customer(client, order_data):
    response = client.post("/orders", json={**order_data, "customer_id": MISSING})
    assert result(response, 404) == {"error": "customer_not_found"}


@pytest.mark.parametrize(("item", "status", "code"), [
    ({"product_id": MISSING, "quantity": 1}, 404, "product_not_found"),
    ({"quantity": 4}, 409, "out_of_stock"),
])
def test_rejected_order_preserves_stock(client, order_data, item, status, code):
    first = order_data["items"][0]
    body = {**order_data, "items": [first, {**first, **item}]}
    assert result(client.post("/orders", json=body), status) == {"error": code}
    assert result(client.get(f"/stock/{first['product_id']}"), 200)["quantity"] == 5


def test_already_paid(client, paid_order):
    order, payment = paid_order
    path = f"/orders/{order['id']}/payments"
    assert result(client.post(path, json=CARD), 409) == {"error": "already_paid"}
    assert result(client.get(path), 200) == [payment]


def test_card_declined_then_retried(client, order):
    path = f"/orders/{order['id']}/payments"
    assert result(client.get(path), 200) == []
    declined_card = {**CARD, "card_number": "4000000000000002"}
    assert result(client.post(path, json=declined_card), 402) == {"error": "card_declined"}
    assert result(client.get(f"/orders/{order['id']}"), 200) == order
    declined, = result(client.get(path), 200)
    assert declined["status"] == "declined"
    assert declined["amount_cents"] == order["total_cents"]
    entries = result(client.get("/accounting/entries"), 200)
    assert all(entry["reference"] != order["reference"] for entry in entries)
    paid = result(client.post(path, json=CARD), 201)
    assert paid["id"] > declined["id"]
    assert result(client.get(path), 200) == [declined, paid]
