def bought_product(shop):
    product = shop.product(stock=1)
    customer = shop.customer()["id"]
    shop.pay(shop.order((product, 1), customer=customer))
    return product, customer


def test_buyer_can_review(shop):
    product, customer = bought_product(shop)
    path = f"/products/{product}/reviews"
    review = shop.post(path, customer_id=customer, rating=4, text="Good")
    assert (review["product_id"], review["customer_id"], review["rating"], review["text"]) == (
        product, customer, 4, "Good"
    )
    assert shop.get(path) == [review]


def test_unpaid_order_does_not_make_customer_a_buyer(shop):
    product = shop.product(stock=1)
    customer = shop.customer()["id"]
    shop.order((product, 1), customer=customer)
    shop.error("POST", f"/products/{product}/reviews", 403, "not_a_buyer",
               customer_id=customer, rating=3, text="Waiting")


def test_duplicate_review_is_rejected(shop):
    product, customer = bought_product(shop)
    path = f"/products/{product}/reviews"
    fields = {"customer_id": customer, "rating": 5, "text": "Good"}
    shop.post(path, **fields)
    shop.error("POST", path, 409, "already_reviewed", **fields)


def test_product_rating_aggregates_reviews(shop):
    product = shop.product(stock=2)
    assert shop.get(f"/products/{product}")["rating_average"] is None
    for rating in (2, 5):
        customer = shop.customer()["id"]
        shop.pay(shop.order((product, 1), customer=customer))
        shop.post(f"/products/{product}/reviews", customer_id=customer, rating=rating, text="Review")
    updated = shop.get(f"/products/{product}")
    assert (updated["review_count"], updated["rating_average"]) == (2, 3.5)
