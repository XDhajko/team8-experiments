import csv
import io


def test_refund_updates_order_and_payment(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.pay(order)
    result = shop.post(f"/orders/{order['id']}/refund", 200)
    assert result["status"] == "refunded"
    assert result["refund"] == {"amount_cents": order["total_cents"], "status": "succeeded"}
    updated, = shop.get(f"/orders/{order['id']}/payments")
    assert (updated["id"], updated["status"]) == (payment["id"], "refunded")


def test_refund_books_negative_amount_without_restocking(shop):
    product = shop.product(stock=7)
    order = shop.order((product, 3))
    shop.pay(order)
    shop.post(f"/orders/{order['id']}/refund", 200)
    assert sorted(row["amount_cents"] for row in shop.entries(order)) == [-369, 369]
    assert shop.get(f"/stock/{product}")["quantity"] == 4


def test_unpaid_order_cannot_be_refunded(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.error("POST", f"/orders/{order['id']}/refund", 409, "order_not_paid")


def test_refund_cannot_be_repeated(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.pay(order)
    path = f"/orders/{order['id']}/refund"
    shop.post(path, 200)
    shop.error("POST", path, 409, "already_refunded")
    assert len(shop.entries(order)) == 2



def test_refund_export_includes_negative_vat(shop):
    order = shop.order((shop.product(price=3, stock=1), 1))
    shop.pay(order)
    shop.post(f"/orders/{order['id']}/refund", 200)
    response = shop.request("GET", "/accounting/export", 200)
    row, = [row for row in csv.DictReader(io.StringIO(response.text))
            if row["reference"] == order["reference"] and int(row["amount_cents"]) < 0]
    assert (row["amount_cents"], row["net_cents"], row["vat_cents"], row["vat_rate"]) == (
        "-3", "-2", "-1", "23",
    )
