import csv
import io
import os


def test_export_has_vat_columns(shop):
    shop.pay(shop.order((shop.product(stock=1), 1)))
    response = shop.request("GET", "/accounting/export", 200)
    columns = next(csv.reader(io.StringIO(response.text)))
    if "B09" in os.environ.get("TEAM8_ACTIVE_CRS", "").split(","):  # B09 changes the header later
        assert columns == ["reference", "line", "product_id", "quantity", "amount_cents", "currency",
                           "booked_at", "net_cents", "vat_cents", "vat_rate"]
    else:
        assert columns == ["reference", "amount_cents", "currency", "booked_at",
                           "net_cents", "vat_cents", "vat_rate"]


def assert_vat(shop, price, net):
    order = shop.order((shop.product(price=price, stock=1), 1))
    shop.pay(order)
    response = shop.request("GET", "/accounting/export", 200)
    row, = [row for row in csv.DictReader(io.StringIO(response.text))
            if row["reference"] == order["reference"]]
    assert int(row["amount_cents"]) == price
    assert int(row["net_cents"]) == net
    assert int(row["vat_cents"]) == price - net
    assert int(row["vat_rate"]) == 23


def test_exact_vat(shop):
    assert_vat(shop, 123, 100)


def test_net_rounds_up(shop):
    assert_vat(shop, 8, 7)
    assert_vat(shop, 2, 2)


def test_net_rounds_down(shop):
    assert_vat(shop, 3, 2)
    assert_vat(shop, 4, 3)
