from concurrent.futures import ThreadPoolExecutor

import pytest

from test_contract import CARD, MISSING, PRODUCT, customer, customer_data, order, order_data, product, result

DECLINED_CARD = {**CARD, "card_number": "4000000000000002"}
MAX_SQLITE_INT = 2**63 - 1


def add_product(client, *, name, price_cents, quantity):
    product = result(client.post(
        "/products",
        json={"name": name, "price_cents": price_cents, "currency": "EUR"},
    ), 201)
    product_id = product["id"]
    stock = result(client.put(f"/stock/{product_id}", json={"quantity": quantity}), 200)
    assert stock == {"product_id": product_id, "quantity": quantity}
    return product_id


def get_quantity(client, product_id):
    return result(client.get(f"/stock/{product_id}"), 200)["quantity"]


def test_order_keeps_item_order_and_historical_prices(client, customer):
    paper = add_product(client, name="Papier", price_cents=320, quantity=10)
    pen = add_product(client, name="Pero", price_cents=150, quantity=8)
    items = [
        {"product_id": pen, "quantity": 3},
        {"product_id": paper, "quantity": 2},
        {"product_id": pen, "quantity": 1},
    ]
    order = result(client.post("/orders", json={
        "customer_id": customer["id"],
        "items": items,
    }), 201)
    assert order["items"] == [
        {**items[0], "unit_price_cents": 150},
        {**items[1], "unit_price_cents": 320},
        {**items[2], "unit_price_cents": 150},
    ]
    assert order["total_cents"] == 1240
    assert get_quantity(client, pen) == 4
    assert get_quantity(client, paper) == 8

    result(client.put(f"/stock/{pen}", json={"quantity": 0}), 200)
    assert result(client.get(f"/orders/{order['id']}"), 200) == order


@pytest.mark.parametrize(
    ("stock", "quantity"),
    [(1, 1), (10, 10), (MAX_SQLITE_INT, MAX_SQLITE_INT)],
)
def test_order_can_consume_exact_stock(client, customer, stock, quantity):
    product_id = add_product(client, name="Bulk screws", price_cents=1, quantity=stock)
    order = result(client.post("/orders", json={
        "customer_id": customer["id"],
        "items": [{"product_id": product_id, "quantity": quantity}],
    }), 201)
    assert order["total_cents"] == quantity
    assert get_quantity(client, product_id) == 0


def test_stock_record_need_not_exist_to_report_out_of_stock(client, customer, product):
    product_id = product["id"]
    response = client.post("/orders", json={
        "customer_id": customer["id"],
        "items": [{"product_id": product_id, "quantity": 1}],
    })
    assert result(response, 409) == {"error": "out_of_stock"}
    assert get_quantity(client, product_id) == 0


def test_oversized_order_total_rolls_back_all_stock(client, customer):
    cheap = add_product(client, name="Screw", price_cents=1, quantity=2)
    expensive = add_product(client, name="Bulk order", price_cents=MAX_SQLITE_INT, quantity=1)
    response = client.post("/orders", json={
        "customer_id": customer["id"],
        "items": [
            {"product_id": cheap, "quantity": 1},
            {"product_id": expensive, "quantity": 1},
        ],
    })
    assert result(response, 422) == {"error": "invalid_request"}
    assert get_quantity(client, cheap) == 2
    assert get_quantity(client, expensive) == 1


def test_competing_orders_do_not_oversell(client, order_data):
    with ThreadPoolExecutor(max_workers=3) as executor:
        responses = list(executor.map(
            lambda _: client.post("/orders", json=order_data),
            range(3),
        ))
    assert sorted(response.status_code for response in responses) == [201, 201, 409]
    failures = [response for response in responses if response.status_code == 409]
    assert failures[0].json() == {"error": "out_of_stock"}
    assert get_quantity(client, order_data["items"][0]["product_id"]) == 1


def test_simultaneous_payments_book_one_entry(client, order):
    path = f"/orders/{order['id']}/payments"
    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(
            lambda _: client.post(path, json=CARD),
            range(2),
        ))
    accepted, refused = sorted(responses, key=lambda response: response.status_code)
    payment = result(accepted, 201)
    assert result(refused, 409) == {"error": "already_paid"}
    assert result(client.get(path), 200) == [payment]
    entries = result(client.get("/accounting/entries"), 200)
    entry, = [row for row in entries if row["reference"] == order["reference"]]
    assert entry["amount_cents"] == payment["amount_cents"]
    assert entry["booked_at"] == payment["created_at"]


def test_maximum_amount_payment_keeps_integer_cents(client, customer):
    product_id = add_product(client, name="Bulk equipment", price_cents=MAX_SQLITE_INT, quantity=1)
    order = result(client.post("/orders", json={
        "customer_id": customer["id"],
        "items": [{"product_id": product_id, "quantity": 1}],
    }), 201)
    payment = result(client.post(f"/orders/{order['id']}/payments", json=CARD), 201)
    assert payment["amount_cents"] == MAX_SQLITE_INT
    entries = result(client.get("/accounting/entries"), 200)
    entry, = [row for row in entries if row["reference"] == order["reference"]]
    assert entry["amount_cents"] == MAX_SQLITE_INT


def test_declined_attempts_are_retained_in_payment_history(client, order):
    path = f"/orders/{order['id']}/payments"
    for _ in range(2):
        assert result(client.post(path, json=DECLINED_CARD), 402) == {"error": "card_declined"}
    accepted = result(client.post(path, json=CARD), 201)
    assert result(client.post(path, json=DECLINED_CARD), 409) == {"error": "already_paid"}
    payments = result(client.get(path), 200)
    assert [row["status"] for row in payments] == ["declined", "declined", "succeeded"]
    assert payments[-1] == accepted
    assert [row["id"] for row in payments] == sorted(row["id"] for row in payments)
    for row in payments:
        assert row["amount_cents"] == order["total_cents"]
        assert row["currency"] == "EUR"
        assert set(row) == {
            "id", "order_id", "method", "status", "amount_cents", "currency", "created_at",
        }


def test_customer_error_precedes_product_and_stock_errors(client):
    response = client.post("/orders", json={
        "customer_id": MISSING,
        "items": [{"product_id": MISSING, "quantity": 1}],
    })
    assert result(response, 404) == {"error": "customer_not_found"}


def test_product_names_round_trip_in_utf8(client):
    body = {**PRODUCT, "name": 'Zošit, "Školský"'}
    created = result(client.post("/products", json=body), 201)
    response = client.get(f"/products/{created['id']}")
    assert result(response, 200) == created
    assert body["name"].encode("utf-8") in response.content.replace(b'\\"', b'"')


def test_export_sorts_by_payment_time(client, order_data):
    first = result(client.post("/orders", json=order_data), 201)
    second = result(client.post("/orders", json=order_data), 201)
    later_order_payment = result(client.post(
        f"/orders/{second['id']}/payments",
        json=CARD,
    ), 201)
    earlier_order_payment = result(client.post(
        f"/orders/{first['id']}/payments",
        json=CARD,
    ), 201)

    response = client.get("/accounting/export")
    assert response.status_code == 200
    assert response.content.startswith(b"reference,amount_cents,currency,booked_at\r\n")
    lines = response.content.splitlines(keepends=True)
    expected = [
        f"{order['reference']},{payment['amount_cents']},EUR,{payment['created_at']}\r\n".encode()
        for order, payment in ((second, later_order_payment), (first, earlier_order_payment))
    ]
    assert [line for line in lines if line in expected] == expected
