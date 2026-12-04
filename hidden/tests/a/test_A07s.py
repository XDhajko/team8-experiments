import io
import re

from pypdf import PdfReader


def invoice_path(order):
    return f"/orders/{order['id']}/invoice"


def test_pending_order_cannot_be_invoiced(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.error("GET", invoice_path(order), 409, "order_not_paid")


def test_paid_order_invoice_is_pdf(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.pay(order)
    response = shop.request("GET", invoice_path(order), 200)
    assert response.headers["content-type"].split(";")[0] == "application/pdf"
    assert response.content.startswith(b"%PDF-")


def test_declined_payment_does_not_produce_invoice(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.error("POST", f"/orders/{order['id']}/payments", 402, "card_declined",
               method="card", card_number="4000000000000002")
    shop.error("GET", invoice_path(order), 409, "order_not_paid")


def test_confirmed_transfer_can_be_invoiced(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.confirm(shop.transfer(order))
    assert shop.request("GET", invoice_path(order), 200).content.startswith(b"%PDF-")


def test_invoice_text_identifies_the_order_and_items(shop):
    first = shop.product(name="Steel travel mug", stock=7, price=489)
    second = shop.product(name="Linen towel", stock=13, price=123)
    order = shop.order((first, 7), (second, 13))
    shop.pay(order)
    response = shop.request("GET", invoice_path(order), 200)
    pages = PdfReader(io.BytesIO(response.content)).pages
    invoice = " ".join(" ".join(page.extract_text().split()) for page in pages)
    assert order["reference"] in invoice
    assert "Steel travel mug" in invoice and "Linen towel" in invoice
    assert re.search(r"(?<!\d)7(?!\d)", invoice) and re.search(r"(?<!\d)13(?!\d)", invoice)
    for price, quantity in [(489, 7), (123, 13)]:
        assert any(re.search(rf"(?<!\d){amount // 100}[.,]{amount % 100:02d}(?!\d)", invoice)
                   for amount in (price, price * quantity)), f"no price for the item at {price} cents"
    euros, cents = divmod(order["total_cents"], 100)
    assert f"{euros}.{cents:02d} EUR" in invoice
