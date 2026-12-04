def test_main_is_default(shop):
    product = shop.product(stock=4)
    main = next(row for row in shop.get("/warehouses") if row["name"] == "Main")
    stock = shop.get(f"/stock/{product}")
    assert stock["quantity"] == 4
    assert {row["warehouse_id"]: row["quantity"] for row in stock["warehouses"]}[main["id"]] == 4


def test_created_warehouse_is_listed(shop):
    warehouse = shop.post("/warehouses", name=shop.name())
    assert warehouse in shop.get("/warehouses")


def test_availability_sums_warehouses(shop):
    warehouse = shop.post("/warehouses", name=shop.name())["id"]
    product = shop.product(stock=2)
    shop.put(f"/stock/{product}", quantity=5, warehouse_id=warehouse)
    assert shop.get(f"/products/{product}")["available"] == 7
    assert shop.get(f"/stock/{product}")["quantity"] == 7


def test_older_warehouse_is_used_first(shop):
    first, second = sorted(shop.post("/warehouses", name=shop.name())["id"] for _ in range(2))
    product = shop.product()
    for warehouse in (second, first):
        shop.put(f"/stock/{product}", quantity=3, warehouse_id=warehouse)
    shop.order((product, 4))
    stock = shop.get(f"/stock/{product}")
    assert stock["quantity"] == 2
    assert [row["warehouse_id"] for row in stock["warehouses"]] == sorted(
        row["warehouse_id"] for row in stock["warehouses"]
    )
    quantities = {row["warehouse_id"]: row["quantity"] for row in stock["warehouses"]}
    assert (quantities.get(first, 0), quantities[second]) == (0, 2)
