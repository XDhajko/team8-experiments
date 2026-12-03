def test_discount_reduces_items(shop):
    product = shop.product(price=500, stock=2)
    shop.post("/discount-codes", code=shop.name(), amount_off_cents=135)
    code = shop.post("/discount-codes", code=shop.name(), amount_off_cents=150)["code"]
    order = shop.order((product, 2), discount_code=code)
    assert order["subtotal_cents"] == 1000
    assert order["discount_cents"] == 150
    assert order["total_cents"] == 850 + order.get("shipping_cents", 0)
    assert shop.get(f"/orders/{order['id']}") == order


def test_discount_cannot_reduce_items_below_zero(shop):
    product = shop.product(price=30, stock=1)
    code = shop.post("/discount-codes", code=shop.name(), amount_off_cents=50)["code"]
    order = shop.order((product, 1), discount_code=code)
    assert order["total_cents"] == order.get("shipping_cents", 0)


def test_order_without_code(shop):
    order = shop.order((shop.product(stock=1), 1))
    assert order["discount_cents"] == 0
    assert order["subtotal_cents"] == 123
    assert order["total_cents"] == 123 + order.get("shipping_cents", 0)


def test_duplicate_discount_code(shop):
    code = shop.name()
    assert shop.post("/discount-codes", code=code, amount_off_cents=10) == {
        "code": code, "amount_off_cents": 10,
    }
    shop.error("POST", "/discount-codes", 409, "code_exists", code=code, amount_off_cents=20)


def test_unknown_discount_code(shop):
    product = shop.product(stock=1)
    shop.error("POST", "/orders", 404, "discount_code_not_found",
               customer_id=shop.customer()["id"], discount_code=shop.name(),
               items=[{"product_id": product, "quantity": 1}])
    assert shop.get(f"/stock/{product}")["quantity"] == 1
