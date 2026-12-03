def test_create_category(shop):
    name = shop.name()
    assert shop.post("/categories", name=name)["name"] == name


def test_duplicate_category(shop):
    name = shop.name()
    shop.post("/categories", name=name)
    shop.error("POST", "/categories", 409, "category_exists", name=name)


def test_product_is_uncategorized_by_default(shop):
    product = shop.product()
    assert shop.get(f"/products/{product}")["category_id"] is None


def test_filter_after_assignment_and_reassignment(shop):
    first, second = [shop.post("/categories", name=shop.name())["id"] for _ in range(2)]
    product = shop.product()
    shop.product()
    route = f"/products/{product}/category"
    assert shop.put(route, category_id=first)["category_id"] == first
    assert [row["id"] for row in shop.get("/products", category_id=first)] == [product]
    shop.put(route, category_id=second)
    assert shop.get("/products", category_id=first) == []
    assert [row["id"] for row in shop.get("/products", category_id=second)] == [product]
