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


def test_expired_transfer(shop):
    order = shop.order((shop.product(stock=1), 1))
    payment = shop.transfer(order)
    shop.advance(16)
    shop.error("POST", "/bank-transfers/confirm", 409, "order_expired",
               transfer_reference=payment["transfer_reference"])



def test_expiry_restores_the_original_stock_distribution(shop):
    product = shop.product(stock=4)
    path = f"/stock/{product}"
    initial = shop.get(path)
    if "warehouses" in initial:
        warehouse = shop.post("/warehouses", name=shop.name())
        shop.put(path, quantity=3, warehouse_id=warehouse["id"])
    initial = shop.get(path)
    order = shop.order((product, 5 if "warehouses" in initial else 3))
    shop.advance(16)
    assert shop.get(f"/orders/{order['id']}")["status"] == "expired"
    assert shop.get(path) == initial
