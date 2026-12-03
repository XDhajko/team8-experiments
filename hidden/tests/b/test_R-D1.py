def test_stock_can_be_set_and_read(shop):
    product = shop.product(stock=9)
    assert shop.get(f"/stock/{product}")["quantity"] == 9


def test_order_consumes_stock(shop):
    product = shop.product(stock=4)
    shop.order((product, 3))
    assert shop.get(f"/stock/{product}")["quantity"] == 1


def test_insufficient_stock_is_rejected(shop):
    product = shop.product(stock=2)
    shop.error("POST", "/orders", 409, "out_of_stock", customer_id=shop.customer()["id"],
               items=[{"product_id": product, "quantity": 3}])
    assert shop.get(f"/stock/{product}")["quantity"] == 2


def test_failure_rolls_back_other_items(shop):
    stocked, empty = shop.product(stock=4), shop.product()
    shop.error("POST", "/orders", 409, "out_of_stock", customer_id=shop.customer()["id"],
               items=[{"product_id": stocked, "quantity": 1}, {"product_id": empty, "quantity": 1}])
    assert shop.get(f"/stock/{stocked}")["quantity"] == 4
