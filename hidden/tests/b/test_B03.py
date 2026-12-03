def test_transfer_starts_pending(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.transfer(order)
    assert payment["status"] == "pending"
    assert payment["method"] == "bank_transfer"
    assert shop.get(f"/orders/{order['id']}")["status"] == "pending_payment"
    assert shop.entries(order) == []


def test_transfer_confirmation_books_payment(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.transfer(order)
    confirmed = shop.confirm(payment)
    assert (confirmed["id"], confirmed["status"]) == (payment["id"], "succeeded")
    assert shop.get(f"/orders/{order['id']}")["status"] == "paid"
    assert [(row["amount_cents"], row["currency"]) for row in shop.entries(order)] == [
        (order["total_cents"], order["currency"])
    ]


def test_transfer_references_are_unique(shop):
    product = shop.product(stock=2)
    first, second = [shop.transfer(shop.order((product, 1))) for _ in range(2)]
    assert first["transfer_reference"] != second["transfer_reference"]


def test_unknown_reference(shop):
    shop.error("POST", "/bank-transfers/confirm", 404, "transfer_not_found",
               transfer_reference=shop.name())


def test_already_paid_transfer(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.transfer(order)
    shop.confirm(payment)
    shop.error("POST", "/bank-transfers/confirm", 409, "already_paid",
               transfer_reference=payment["transfer_reference"])
    assert len(shop.entries(order)) == 1


def test_expired_transfer(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.transfer(order)
    shop.advance(16)
    shop.error("POST", "/bank-transfers/confirm", 409, "order_expired",
               transfer_reference=payment["transfer_reference"])
