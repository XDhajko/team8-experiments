import csv
from datetime import datetime
import io


def export(shop):
    response = shop.request("GET", "/accounting/export", 200)
    return list(csv.DictReader(io.StringIO(response.text)))


def test_export_is_csv(shop):
    shop.pay(shop.order((shop.product(stock=1), 1)))
    response = shop.request("GET", "/accounting/export", 200)
    assert response.headers["content-type"].split(";")[0] == "text/csv"
    assert next(csv.reader(io.StringIO(response.text)))[:1] == ["reference"]
    # byte-identical: the original script writes with the csv module's CRLF line ends and one of these headers
    body = response.content
    assert body.endswith(b"\r\n") and body.count(b"\n") == body.count(b"\r\n")
    assert body.split(b"\r\n")[0] in {
        b"reference,amount_cents,currency,booked_at",
        b"reference,amount_cents,currency,booked_at,net_cents,vat_cents,vat_rate",
        b"reference,line,product_id,quantity,amount_cents,currency,booked_at,net_cents,vat_cents,vat_rate",
    }


def test_unpaid_order_is_absent(shop):
    order = shop.order((shop.product(stock=1), 1))
    assert order["reference"] not in {row["reference"] for row in export(shop)}


def test_paid_order_export_matches_booking(shop):
    order = shop.order((shop.product(stock=2, price=357), 2))
    shop.pay(order)
    entry, = shop.entries(order)
    row, = [row for row in export(shop) if row["reference"] == order["reference"]]
    assert int(row["amount_cents"]) == entry["amount_cents"] == 714
    assert row["currency"] == entry["currency"] == "EUR"


def test_export_orders_bookings_by_time_and_reference(shop):
    product = shop.product(stock=2)
    orders = [shop.order((product, 1)) for _ in range(2)]
    for order in reversed(orders):
        shop.pay(order)
    refs = {order["reference"] for order in orders}
    keys = [(datetime.fromisoformat(row["booked_at"]), row["reference"]) for row in export(shop) if row["reference"] in refs]
    assert len(keys) == 2
    assert keys == sorted(keys)
