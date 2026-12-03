def test_extra_price_preserves_eur_price(shop):
    product = shop.product(price=130)
    updated = shop.put(f"/products/{product}/prices/CZK", price_cents=3200)
    assert updated["prices"] == {"EUR": 130, "CZK": 3200}
    assert (updated["price_cents"], updated["currency"]) == (130, "EUR")


def test_unknown_currency(shop):
    product = shop.product()
    shop.error("PUT", f"/products/{product}/prices/GBP", 422, "unsupported_currency", price_cents=50)


def test_missing_price(shop):
    product = shop.product(stock=1)
    shop.error("POST", "/orders", 422, "price_not_available", currency="USD",
               customer_id=shop.customer()["id"], items=[{"product_id": product, "quantity": 1}])


def test_currency_flows_through_payment_and_accounts(shop):
    product = shop.product(stock=3)
    shop.put(f"/products/{product}/prices/USD", price_cents=375)
    order = shop.order((product, 3), currency="USD")
    assert (order["total_cents"], order["currency"]) == (1125, "USD")
    payment = shop.pay(order)
    assert (payment["amount_cents"], payment["currency"]) == (1125, "USD")
    assert [(row["amount_cents"], row["currency"]) for row in shop.entries(order)] == [(1125, "USD")]


def test_eur_discount_cannot_be_used_in_czk(shop):
    product = shop.product(stock=1)
    shop.put(f"/products/{product}/prices/CZK", price_cents=500)
    code = shop.post("/discount-codes", code=shop.name(), amount_off_cents=50)["code"]
    shop.error("POST", "/orders", 422, "discount_currency_mismatch", currency="CZK",
               discount_code=code, customer_id=shop.customer()["id"],
               items=[{"product_id": product, "quantity": 1}])
