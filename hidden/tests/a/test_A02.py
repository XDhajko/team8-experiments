def test_new_product_has_zero_availability(shop):
    assert shop.get(f"/products/{shop.product()}")["available"] == 0


def test_stock_is_visible_in_product_detail(shop):
    product = shop.product(stock=7)
    assert shop.get(f"/products/{product}")["available"] == 7


def test_stock_is_visible_in_catalog(shop):
    product = shop.product(stock=9)
    assert next(row for row in shop.get("/products") if row["id"] == product)["available"] == 9


def test_order_reduces_availability(shop):
    product = shop.product(stock=8)
    shop.order((product, 3))
    assert shop.get(f"/products/{product}")["available"] == 5
