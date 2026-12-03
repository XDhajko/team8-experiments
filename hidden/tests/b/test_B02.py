def test_pending_at_fourteen_minutes(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.advance(14)
    assert shop.get(f"/orders/{order['id']}")["status"] == "pending_payment"


def test_expiry_restores_stock(shop):
    product = shop.product(stock=4)
    order = shop.order((product, 2))
    shop.advance(16)
    assert shop.get(f"/orders/{order['id']}")["status"] == "expired"
    assert shop.get(f"/stock/{product}")["quantity"] == 4


def test_expired_card_payment(shop):
    order = shop.order((shop.product(stock=1), 1))
    shop.advance(16)
    shop.error("POST", f"/orders/{order['id']}/payments", 409, "order_expired",
               method="card", card_number="4242424242424242")
    assert shop.entries(order) == []


def test_paid_orders_do_not_expire(shop):
    product = shop.product(stock=2)
    order = shop.order((product, 1))
    shop.pay(order)
    shop.advance(16)
    assert shop.get(f"/orders/{order['id']}")["status"] == "paid"
    assert shop.get(f"/stock/{product}")["quantity"] == 1
