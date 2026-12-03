def test_new_wishlist_is_empty(shop):
    customer = shop.customer()["id"]
    assert shop.get(f"/customers/{customer}/wishlist") == []


def test_repeated_add_is_idempotent(shop):
    customer = shop.customer()["id"]
    product = shop.product(stock=3, name="Travel mug")
    path = f"/customers/{customer}/wishlist"
    for _ in range(2):
        shop.request("PUT", f"{path}/{product}", 204)
    assert shop.get(path) == [{
        "product_id": product, "name": "Travel mug", "price_cents": 123,
        "currency": "EUR", "available": 3,
    }]


def test_wishlist_uses_addition_order(shop):
    customer = shop.customer()["id"]
    products = [shop.product(), shop.product()]
    path = f"/customers/{customer}/wishlist"
    for product in reversed(products):
        shop.request("PUT", f"{path}/{product}", 204)
    assert [row["product_id"] for row in shop.get(path)] == products[::-1]


def test_remove_only_affects_current_customer(shop):
    product = shop.product()
    first, second = [f"/customers/{shop.customer()['id']}/wishlist" for _ in range(2)]
    for path in (first, second):
        shop.request("PUT", f"{path}/{product}", 204)
    shop.request("DELETE", f"{first}/{product}", 204)
    assert shop.get(first) == []
    assert [row["product_id"] for row in shop.get(second)] == [product]
