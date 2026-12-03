def test_card_payment_completes_order(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.pay(order)
    assert payment["status"] == "succeeded"
    assert shop.get(f"/orders/{order['id']}")["status"] == "paid"


def test_decline_records_attempt_and_leaves_order_pending(shop):
    order = shop.order((shop.product(stock=1), 1))
    path = f"/orders/{order['id']}/payments"
    shop.error("POST", path, 402, "card_declined", method="card", card_number="4000000000000002")
    assert [row["status"] for row in shop.get(path)] == ["declined"]
    assert shop.get(f"/orders/{order['id']}")["status"] == "pending_payment"


def test_transfer_remains_confirmable(shop):
    order = shop.order((shop.product(stock=1), 1))
    assert shop.confirm(shop.transfer(order))["status"] == "succeeded"


def test_successful_payment_is_recorded_once(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.pay(order)
    shop.error("POST", f"/orders/{order['id']}/payments", 409, "already_paid",
               method="card", card_number="4242424242424242")
    assert len(shop.entries(order)) == 1
