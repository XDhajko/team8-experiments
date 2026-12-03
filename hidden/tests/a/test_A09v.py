def test_guest_order_is_payable(shop):
    guest = {"name": shop.name(), "email": "visitor@example.test"}
    order = shop.order((shop.product(stock=1), 1), guest=guest)
    assert order["customer_id"] is None
    assert order["guest"] == guest
    shop.pay(order)
    paid = shop.get(f"/orders/{order['id']}")
    assert (paid["status"], paid["guest"]) == ("paid", guest)


def test_registered_order_has_no_guest(shop):
    customer = shop.customer()["id"]
    order = shop.order((shop.product(stock=1), 1), customer=customer)
    assert order["guest"] is None
    assert shop.get(f"/customers/{customer}/orders") == [order]


def test_guest_order_is_not_in_customer_history(shop):
    customer = shop.customer()
    guest = {field: customer[field] for field in ("name", "email")}
    shop.order((shop.product(stock=1), 1), guest=guest)
    assert shop.get(f"/customers/{customer['id']}/orders") == []


def test_checkout_identity_is_exclusive(shop):
    customer = shop.customer()
    items = [{"product_id": shop.product(stock=2), "quantity": 1}]
    shop.error("POST", "/orders", 422, "invalid_request", items=items)
    shop.error("POST", "/orders", 422, "invalid_request", items=items, customer_id=customer["id"],
               guest={field: customer[field] for field in ("name", "email")})
