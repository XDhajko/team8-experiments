def test_unset_weight_is_zero(shop):
    product = shop.product(stock=1)
    assert shop.get(f"/products/{product}")["weight_grams"] == 0
    assert shop.order((product, 1))["shipping_cents"] == 390


def test_shipping_bracket_boundaries(shop):
    for weight, shipping in [(1000, 390), (1001, 590), (5000, 590), (5001, 990)]:
        product = shop.product(stock=1)
        assert shop.put(f"/products/{product}/weight", weight_grams=weight)["weight_grams"] == weight
        order = shop.order((product, 1))
        assert (order["shipping_cents"], order["total_cents"]) == (shipping, 123 + shipping)


def test_shipping_counts_quantity_and_multiple_products(shop):
    first, second = [shop.product(stock=3) for _ in range(2)]
    for product in (first, second):
        shop.put(f"/products/{product}/weight", weight_grams=400)
    assert shop.order((first, 2), (second, 1))["shipping_cents"] == 590


def test_discount_never_reduces_shipping(shop):
    product = shop.product(stock=1)
    code = shop.post("/discount-codes", code=shop.name(), amount_off_cents=1000)["code"]
    order = shop.order((product, 1), discount_code=code)
    assert order["total_cents"] == order["shipping_cents"] == 390
    assert shop.pay(order)["amount_cents"] == 390
