def test_backorder_is_opt_in(shop):
    product = shop.product(stock=1)
    shop.error("POST", "/orders", 409, "out_of_stock", customer_id=shop.customer()["id"],
               items=[{"product_id": product, "quantity": 3}])
    order = shop.order((product, 3), allow_backorder=True)
    assert order["status"] == "backordered"
    assert order["items"][0]["backordered_quantity"] == 2


def test_fully_stocked_items_are_not_backordered(shop):
    first, second = shop.product(stock=2), shop.product()
    order = shop.order((first, 1), (second, 2), allow_backorder=True)
    assert {row["product_id"]: row["backordered_quantity"] for row in order["items"]} == {
        first: 0, second: 2,
    }


def test_backorder_cannot_be_paid(shop):
    order = shop.order((shop.product(), 1), allow_backorder=True)
    shop.error("POST", f"/orders/{order['id']}/payments", 409, "order_backordered",
               method="card", card_number="4242424242424242")


def test_new_stock_fills_oldest_first(shop):
    product = shop.product()
    first, second = [shop.order((product, 2), allow_backorder=True) for _ in range(2)]
    shop.put(f"/stock/{product}", quantity=3)
    assert shop.get(f"/orders/{first['id']}")["status"] == "pending_payment"
    current = shop.get(f"/orders/{second['id']}")
    assert current["status"] == "backordered"
    assert current["items"][0]["backordered_quantity"] == 1


def test_reservation_clock_starts_after_backorder_is_filled(shop):
    product = shop.product()
    order = shop.order((product, 1), allow_backorder=True)
    shop.advance(16)
    path = f"/orders/{order['id']}"
    assert shop.get(path)["status"] == "backordered"
    shop.put(f"/stock/{product}", quantity=1)
    shop.advance(14)
    assert shop.get(path)["status"] == "pending_payment"
    shop.advance(2)
    assert shop.get(path)["status"] == "expired"
    assert shop.get(f"/stock/{product}")["quantity"] == 1
