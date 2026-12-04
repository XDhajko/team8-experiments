from datetime import datetime


def test_empty_history(shop):
    customer = shop.customer()["id"]
    assert shop.get(f"/customers/{customer}/orders") == []


def test_history_is_customer_specific(shop):
    customer = shop.customer()["id"]
    product = shop.product(stock=2)
    own = shop.order((product, 1), customer=customer)
    shop.order((product, 1))
    assert [row["id"] for row in shop.get(f"/customers/{customer}/orders")] == [own["id"]]


def test_history_newest_first(shop):
    customer = shop.customer()["id"]
    product = shop.product(stock=3)
    orders = [shop.order((product, 1), customer=customer) for _ in range(3)]
    expected = sorted(orders, key=lambda row: (datetime.fromisoformat(row["created_at"]), row["id"]), reverse=True)
    assert shop.get(f"/customers/{customer}/orders") == expected


def test_history_shows_updated_order(shop):
    customer = shop.customer()["id"]
    order = shop.order((shop.product(stock=1), 1), customer=customer)
    shop.pay(order)
    assert shop.get(f"/customers/{customer}/orders") == [shop.get(f"/orders/{order['id']}")]
