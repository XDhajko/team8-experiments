def ids(shop, **params):
    return {row["id"] for row in shop.get("/products", **params)}


def test_search_matches_inside_name(shop):
    term = shop.name()
    product = shop.product(name=f"Green {term} cloth")
    assert ids(shop, q=term) == {product}


def test_search_ignores_case(shop):
    term = shop.name()
    product = shop.product(name=term.upper())
    assert ids(shop, q=term.lower()) == {product}


def test_search_excludes_unmatched_products(shop):
    shop.product()
    assert ids(shop, q=shop.name()) == set()


def test_search_combines_with_category_filter(shop):
    term = shop.name()
    selected, other_category, other_name = [
        shop.product(name=f"{term} {suffix}") for suffix in ("box", "bag", "bowl")
    ]
    first, second = [shop.post("/categories", name=shop.name())["id"] for _ in range(2)]
    for product, category in [(selected, first), (other_category, second), (other_name, first)]:
        shop.put(f"/products/{product}/category", category_id=category)
    assert ids(shop, q=f"{term} bo", category_id=first) == {selected, other_name}
    assert ids(shop, q=f"{term} bag", category_id=first) == set()
