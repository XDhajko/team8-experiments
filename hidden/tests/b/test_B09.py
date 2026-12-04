import csv
from datetime import datetime
import io


def rows_for(shop, order):
    export = shop.request("GET", "/accounting/export", 200)
    reader = csv.DictReader(io.StringIO(export.text))
    assert reader.fieldnames == [
        "reference", "line", "product_id", "quantity", "amount_cents", "currency",
        "booked_at", "net_cents", "vat_cents", "vat_rate",
    ]
    return [row for row in reader if row["reference"] == order["reference"]]


def test_export_has_one_numbered_row_per_item(shop):
    first = shop.product(stock=2, price=800)
    second = shop.product(stock=1, price=11)
    order = shop.order((first, 2), (second, 1))
    shop.pay(order)
    rows = rows_for(shop, order)
    assert [int(row["line"]) for row in rows] == [1, 2]
    assert {int(row["product_id"]): (int(row["quantity"]), int(row["amount_cents"]))
            for row in rows} == {first: (2, 1600), second: (1, 11)}


def test_vat_is_rounded_on_each_item_row(shop):
    first, second = [shop.product(stock=1, price=3) for _ in range(2)]
    order = shop.order((first, 1), (second, 1))
    shop.pay(order)
    assert [(row["net_cents"], row["vat_cents"], row["vat_rate"])
            for row in rows_for(shop, order)] == [("2", "1", "23")] * 2


def test_refund_exports_negative_item_amounts(shop):
    first, second = [shop.product(stock=2, price=3) for _ in range(2)]
    order = shop.order((first, 1), (second, 2))
    shop.pay(order)
    shop.post(f"/orders/{order['id']}/refund", 200)
    rows = [row for row in rows_for(shop, order) if int(row["amount_cents"]) < 0]
    assert {int(row["product_id"]): (int(row["amount_cents"]), int(row["net_cents"]),
                                    int(row["vat_cents"])) for row in rows} == {
        first: (-3, -2, -1), second: (-6, -5, -1),
    }


def test_export_rows_are_sorted(shop):
    product = shop.product(stock=2)
    orders = [shop.order((product, 1)) for _ in range(2)]
    for order in reversed(orders):
        shop.pay(order)
    response = shop.request("GET", "/accounting/export", 200)
    keys = [(datetime.fromisoformat(row["booked_at"]), row["reference"], int(row["line"]))
            for row in csv.DictReader(io.StringIO(response.text))
            if row["reference"] in {order["reference"] for order in orders}]
    assert len(keys) == 2
    assert keys == sorted(keys)
