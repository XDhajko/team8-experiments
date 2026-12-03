import csv
import io
from datetime import datetime


def export(shop):
    response = shop.request("GET", "/accounting/export", 200)
    reader = csv.DictReader(io.StringIO(response.text))
    assert reader.fieldnames == ["reference", "amount_cents", "currency", "booked_at"]
    return list(reader)


def test_card_booking_is_exported(shop):
    order = shop.order((shop.product(price=543, stock=1), 1))
    shop.pay(order)
    rows = [row for row in export(shop) if row["reference"] == order["reference"]]
    assert [(row["amount_cents"], row["currency"]) for row in rows] == [("543", "EUR")]


def test_foreign_currency_booking_is_exported(shop):
    product = shop.product(stock=2)
    shop.put(f"/products/{product}/prices/CZK", price_cents=1455)
    order = shop.order((product, 2), currency="CZK")
    shop.pay(order)
    rows = [row for row in export(shop) if row["reference"] == order["reference"]]
    assert [(row["amount_cents"], row["currency"]) for row in rows] == [("2910", "CZK")]


def test_pending_transfer_is_excluded_until_confirmed(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.transfer(order)
    assert order["reference"] not in {row["reference"] for row in export(shop)}
    shop.confirm(payment)
    assert order["reference"] in {row["reference"] for row in export(shop)}


def test_export_matches_entries_and_sort_order(shop):
    product = shop.product(stock=2)
    orders = [shop.order((product, 1)) for _ in range(2)]
    for order in reversed(orders):
        shop.pay(order)
    references = {order["reference"] for order in orders}
    rows = [row for row in export(shop) if row["reference"] in references]
    assert len(rows) == 2
    keys = [(datetime.fromisoformat(row["booked_at"]), row["reference"]) for row in rows]
    assert keys == sorted(keys)
    for order in orders:
        entry, = shop.entries(order)
        row, = [row for row in rows if row["reference"] == order["reference"]]
        assert datetime.fromisoformat(row["booked_at"]) == datetime.fromisoformat(entry["booked_at"])
