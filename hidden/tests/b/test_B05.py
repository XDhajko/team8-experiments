def warehouse(shop, region):
    return shop.post("/warehouses", name=shop.name(), region=region)["id"]


def quantities(shop, product):
    stock = shop.get(f"/stock/{product}")
    rows = stock["warehouses"]
    assert stock["quantity"] == sum(row["quantity"] for row in rows)
    ids = [row["warehouse_id"] for row in rows]
    assert ids == sorted(ids)
    return {row["warehouse_id"]: row["quantity"] for row in rows}


def test_default_region_is_west(shop):
    assert shop.customer()["region"] == "west"


def test_region_precedes_warehouse_id(shop):
    product = shop.product()
    west = warehouse(shop, "west")
    east = warehouse(shop, "east")
    for identifier in (west, east):
        shop.put(f"/stock/{product}", quantity=4, warehouse_id=identifier)
    shop.order((product, 2), customer=shop.customer(region="east")["id"])
    stock = quantities(shop, product)
    assert (stock[west], stock[east]) == (4, 2)


def test_falls_back_to_other_regions_in_id_order(shop):
    product = shop.product()
    west, east, central = [warehouse(shop, region) for region in ("west", "east", "central")]
    for identifier in (west, east, central):
        shop.put(f"/stock/{product}", quantity=4, warehouse_id=identifier)
    shop.order((product, 6), customer=shop.customer(region="east")["id"])
    stock = quantities(shop, product)
    first, second = sorted((west, central))  # other regions are used in ascending warehouse_id
    assert (stock[first], stock.get(east, 0), stock[second]) == (2, 0, 4)


def test_expired_stock_returns_to_original_warehouses(shop):
    product = shop.product(stock=4)
    east = warehouse(shop, "east")
    shop.put(f"/stock/{product}", quantity=2, warehouse_id=east)
    before = quantities(shop, product)
    order = shop.order((product, 3), customer=shop.customer(region="east")["id"])
    shop.advance(16)
    assert shop.get(f"/orders/{order['id']}")["status"] == "expired"
    assert quantities(shop, product) == before
