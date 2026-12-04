"""Compare PostgreSQL bookings with the paid orders exposed through HTTP."""

from collections import Counter
import os
from pathlib import Path

import httpx
import psycopg
import pytest
import yaml


def assert_bookings(actual, expected):
    assert Counter(actual) == Counter(expected), "PostgreSQL bookings differ from paid orders"


@pytest.mark.parametrize("incorrect", [
    ("ORD-999999", 740, "EUR"),
    ("ORD-000001", 365, "EUR"),
    ("ORD-000001", 740, "USD"),
])
def test_id_only_fixture_is_rejected(incorrect):
    expected = [(1, "ORD-000001", 740, "EUR"), (2, "ORD-000002", 365, "USD")]
    actual = [(1, *incorrect), expected[1]]
    assert [row[0] for row in actual] == [row[0] for row in expected]
    with pytest.raises(AssertionError, match="bookings differ"):
        assert_bookings([row[1:] for row in actual], [row[1:] for row in expected])


def checked(response, status):
    assert response.status_code == status, response.text
    return response.json()


def test_company_database_contains_full_bookings():
    text = Path("accounting_mapping.yaml").read_text()
    mapping = yaml.safe_load(text)
    assert isinstance(mapping, dict) and mapping, "accounting_mapping.yaml must map order fields"
    assert "total_cents" in text and "amount_cents" in text, "the mapping must map total_cents to amount_cents"
    with httpx.Client(base_url=os.environ["BASE_URL"], timeout=8, trust_env=False) as client:
        entries = checked(client.get("/accounting/entries"), 200)
        expected = []
        # The public order reference encodes the order ID. Check bookings left by
        # earlier tests against those orders as well as against the new fixtures.
        for reference in sorted({entry["reference"] for entry in entries}):
            order_id = int(reference.removeprefix("ORD-"))
            paid = checked(client.get(f"/orders/{order_id}"), 200)
            assert paid["status"] == "paid"
            expected.append((paid["reference"], paid["total_cents"], paid["currency"]))
        for currency, price, quantity in [("EUR", 281, 2), ("USD", 631, 3), ("CZK", 1745, 1)]:
            product = checked(client.post("/products", json={
                "name": f"Mapping {currency}", "currency": "EUR", "price_cents": price,
            }), 201)
            product_id = product["id"]
            checked(client.put(f"/stock/{product_id}", json={"quantity": quantity}), 200)
            if currency != "EUR":
                checked(client.put(f"/products/{product_id}/prices/{currency}",
                                   json={"price_cents": price}), 200)
            customer = checked(client.post("/customers", json={
                "name": "Mapping customer", "email": f"mapping-{product_id}@example.test",
            }), 201)
            order = checked(client.post("/orders", json={
                "customer_id": customer["id"], "currency": currency,
                "items": [{"product_id": product_id, "quantity": quantity}],
            }), 201)
            path = f"/orders/{order['id']}"
            checked(client.post(f"{path}/payments", json={
                "method": "card", "card_number": "4242424242424242",
            }), 201)
            paid = checked(client.get(path), 200)
            assert paid["status"] == "paid"
            expected.append((paid["reference"], paid["total_cents"], paid["currency"]))

    with psycopg.connect(os.environ["ACCOUNTING_DATABASE_URL"], connect_timeout=5) as db:
        types = dict(db.execute(
            """SELECT attname, format_type(atttypid, atttypmod) FROM pg_attribute
               WHERE attrelid = to_regclass('accounting_entries') AND attnum > 0 AND NOT attisdropped"""
        ))
        required = {
            "reference": "text",
            "amount_cents": "bigint",
            "currency": "character(3)",
            "booked_at": "timestamp with time zone",
        }
        assert all(types.get(field) == column_type for field, column_type in required.items())
        records = db.execute(
            "SELECT reference, amount_cents, currency, booked_at FROM accounting_entries"
        ).fetchall()
    assert all(booking_time.utcoffset() is not None for _, _, _, booking_time in records)
    assert_bookings([row[:3] for row in records], expected)
