import pytest

from test_contract import CARD, PRODUCT, customer, customer_data, order, order_data, product, result


@pytest.mark.parametrize("price", [0, -1, 1.5, True, "100", None, 2**63])
def test_product_price_requires_positive_integer_cents(client, price):
    response = client.post("/products", json={**PRODUCT, "price_cents": price})
    assert result(response, 422) == {"error": "invalid_request"}


@pytest.mark.parametrize("quantity", [-1, 1.5, True, "1", None, 2**63])
def test_invalid_stock_quantity_does_not_change_stock(client, product, quantity):
    path = f"/stock/{product['id']}"
    original = result(client.put(path, json={"quantity": 2}), 200)
    response = client.put(path, json={"quantity": quantity})
    assert result(response, 422) == {"error": "invalid_request"}
    assert result(client.get(path), 200) == original


@pytest.mark.parametrize("customer_id", [0, -1, True, 1.0, "1", None, 2**63])
def test_order_rejects_invalid_customer_id(client, order_data, customer_id):
    response = client.post("/orders", json={**order_data, "customer_id": customer_id})
    assert result(response, 422) == {"error": "invalid_request"}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("product_id", 0),
        ("product_id", 2**63),
        ("product_id", "1"),
        ("product_id", True),
        ("quantity", 0),
        ("quantity", 2**63),
        ("quantity", 1.0),
        ("quantity", False),
    ],
)
def test_invalid_order_item_leaves_stock_unchanged(client, order_data, field, value):
    item, = order_data["items"]
    response = client.post("/orders", json={
        **order_data,
        "items": [item, {**item, field: value}],
    })
    assert result(response, 422) == {"error": "invalid_request"}
    stock = result(client.get(f"/stock/{item['product_id']}"), 200)
    assert stock["quantity"] == 5


@pytest.mark.parametrize("card_number", [4242424242424242, None, [], {}, True])
def test_invalid_card_body_is_not_recorded_as_attempt(client, order, card_number):
    path = f"/orders/{order['id']}/payments"
    response = client.post(path, json={**CARD, "card_number": card_number})
    assert result(response, 422) == {"error": "invalid_request"}
    assert result(client.get(path), 200) == []


@pytest.mark.parametrize("path", [
    "/products/no-id",
    "/stock/no-id",
    "/customers/no-id",
    "/orders/no-id",
    "/orders/no-id/payments",
])
def test_non_integer_path_ids_use_contract_error_shape(client, path):
    assert result(client.get(path), 422) == {"error": "invalid_request"}


@pytest.mark.parametrize("body", [b"", b"null", b"[]", b"true", b"{}"])
def test_products_require_object_with_all_fields(client, body):
    response = client.post("/products", content=body, headers={"Content-Type": "application/json"})
    assert result(response, 422) == {"error": "invalid_request"}


def test_unknown_request_fields_are_rejected(client, order_data):
    item, = order_data["items"]
    response = client.post("/orders", json={
        **order_data,
        "items": [{**item, "unit_price_cents": 1}],
    })
    assert result(response, 422) == {"error": "invalid_request"}
