def test_default_is_unsubscribed(shop):
    customer = shop.customer()
    assert customer["newsletter"] is False
    assert customer["id"] not in {row["customer_id"] for row in shop.get("/newsletter/subscribers")}


def test_registration_can_subscribe(shop):
    customer = shop.customer(newsletter=True)
    assert customer["newsletter"] is True
    assert {"customer_id": customer["id"], "email": customer["email"]} in shop.get(
        "/newsletter/subscribers"
    )


def test_subscription_can_be_removed(shop):
    customer = shop.customer(newsletter=True)
    path = f"/customers/{customer['id']}/newsletter"
    assert shop.put(path, subscribed=False)["newsletter"] is False
    assert customer["id"] not in {row["customer_id"] for row in shop.get("/newsletter/subscribers")}


def test_subscribers_are_ordered_by_customer(shop):
    ids = [shop.customer()["id"] for _ in range(2)]
    for customer in reversed(ids):
        assert shop.put(f"/customers/{customer}/newsletter", subscribed=True)["newsletter"] is True
    assert [row["customer_id"] for row in shop.get("/newsletter/subscribers")
            if row["customer_id"] in ids] == sorted(ids)
