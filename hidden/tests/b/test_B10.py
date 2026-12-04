import hashlib
import hmac
import os


def signed(payment_id):
    message = f"{payment_id}:settled".encode()
    secret = os.environ["PAYMENT_CALLBACK_SECRET"].encode()
    return {"payment_id": payment_id, "status": "settled",
            "signature": hmac.new(secret, message, hashlib.sha256).hexdigest()}


def test_card_payment_starts_unsettled(shop):
    order = shop.order((shop.product(stock=1), 1))
    assert shop.pay(order)["settled"] is False


def test_signed_callback_settles_payment(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.pay(order)
    updated = shop.post("/payments/callback", 200, **signed(payment["id"]))
    assert (updated["id"], updated["settled"]) == (payment["id"], True)
    assert shop.get(f"/orders/{order['id']}/payments")[0]["settled"] is True


def test_callback_rejects_signature_for_another_payment(shop):
    product = shop.product(stock=2)
    first, second = [shop.pay(shop.order((product, 1))) for _ in range(2)]
    request = signed(first["id"])
    request["payment_id"] = second["id"]
    shop.error("POST", "/payments/callback", 401, "invalid_signature", **request)
    payment, = [row for row in shop.get(f"/orders/{second['order_id']}/payments") if row["id"] == second["id"]]
    assert payment["settled"] is False


def test_confirming_transfer_settles_payment(shop):
    order = shop.order((shop.product(stock=1), 1))
    pending = shop.transfer(order)
    assert pending["settled"] is False
    assert shop.confirm(pending)["settled"] is True
