import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import serve

ROOT = Path(__file__).resolve().parents[1]
DATABASE = Path("data/shop.sqlite3")


@pytest.fixture
def shop(tmp_path):
    for directory in ("app", "scripts"):
        shutil.copytree(
            ROOT / directory,
            tmp_path / directory,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
    return tmp_path


def run_script(shop, script):
    subprocess.run([sys.executable, f"scripts/{script}.py"], cwd=shop, check=True)


def shop_rows(shop, query, values=()):
    with sqlite3.connect(shop / DATABASE) as db:
        return db.execute(query, values).fetchall()


def test_migration_creates_new_shop_before_seed(shop):
    assert not (shop / DATABASE).exists()
    run_script(shop, "migrate")
    assert (shop / DATABASE).is_file()
    tables = shop_rows(
        shop,
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name",
    )
    assert tables == [
        ("accounting_entries",),
        ("customers",),
        ("order_items",),
        ("orders",),
        ("payments",),
        ("products",),
        ("stock_levels",),
    ]
    assert shop_rows(shop, "SELECT id FROM products") == []
    assert shop_rows(shop, "SELECT id FROM customers") == []


def test_seeding_twice_does_not_duplicate_fixture(shop):
    run_script(shop, "migrate")
    run_script(shop, "seed")
    run_script(shop, "seed")
    products = shop_rows(shop, "SELECT id, name, price_cents, currency FROM products")
    product, = products
    assert product[1:] == ("Demo notebook", 450, "EUR")
    assert shop_rows(shop, "SELECT product_id, quantity FROM stock_levels") == [(product[0], 25)]
    assert shop_rows(shop, "SELECT name, email FROM customers") == [
        ("Demo customer", "demo@example.test"),
    ]


def test_migration_and_seed_keep_existing_stock(shop):
    run_script(shop, "migrate")
    run_script(shop, "seed")
    with sqlite3.connect(shop / DATABASE) as db:
        db.execute("UPDATE stock_levels SET quantity = 0")
        db.execute(
            "INSERT INTO customers (name, email) VALUES (?, ?)",
            ("Existing customer", "existing@example.test"),
        )

    run_script(shop, "migrate")
    run_script(shop, "seed")

    assert shop_rows(shop, "SELECT quantity FROM stock_levels") == [(0,)]
    assert shop_rows(shop, "SELECT email FROM customers ORDER BY id") == [
        ("demo@example.test",),
        ("existing@example.test",),
    ]


def test_resetting_data_recreates_the_seed_fixture(shop):
    run_script(shop, "migrate")
    run_script(shop, "seed")
    original = shop_rows(shop, "SELECT * FROM products")
    with sqlite3.connect(shop / DATABASE) as db:
        db.execute(
            "INSERT INTO products (name, price_cents, currency) VALUES (?, ?, ?)",
            ("Old product", 1, "EUR"),
        )
    shutil.rmtree(shop / "data")
    run_script(shop, "migrate")
    run_script(shop, "seed")
    assert shop_rows(shop, "SELECT * FROM products") == original


@pytest.fixture
def local_server(shop):
    run_script(shop, "migrate")
    with serve(shop) as http:
        yield http


def test_empty_accounting_database_exports_header_only(local_server):
    entries = local_server.get("/accounting/entries")
    assert entries.status_code == 200
    assert entries.content == b"[]"
    exported = local_server.get("/accounting/export")
    assert exported.status_code == 200
    assert exported.headers["content-type"] == "text/csv; charset=utf-8"
    assert exported.content == b"reference,amount_cents,currency,booked_at\r\n"


def test_export_orders_timestamp_ties_by_reference(shop, local_server):
    first = "2026-12-01T10:00:00+00:00"
    second = "2026-12-02T10:00:00+00:00"
    with sqlite3.connect(shop / DATABASE) as db:
        db.executemany(
            """
            INSERT INTO accounting_entries (reference, amount_cents, currency, booked_at)
            VALUES (?, ?, ?, ?)
            """,
            [
                ("ORD-000003", 200, "EUR", second),
                ("ORD-000002", 300, "EUR", first),
                ("ORD-000001", 100, "EUR", first),
            ],
        )
    export = local_server.get("/accounting/export")
    assert export.status_code == 200
    assert export.content == (
        "reference,amount_cents,currency,booked_at\r\n"
        f"ORD-000001,100,EUR,{first}\r\n"
        f"ORD-000002,300,EUR,{first}\r\n"
        f"ORD-000003,200,EUR,{second}\r\n"
    ).encode()
    entries = local_server.get("/accounting/entries").json()
    assert [entry["reference"] for entry in entries] == [
        "ORD-000003", "ORD-000002", "ORD-000001",
    ]


def test_export_escapes_utf8_delimiters_and_quotes(shop, local_server):
    with sqlite3.connect(shop / DATABASE) as db:
        db.execute(
            """
            INSERT INTO accounting_entries (reference, amount_cents, currency, booked_at)
            VALUES (?, ?, ?, ?)
            """,
            ('Účto, "A"', 101, "EUR", "2026-12-01T10:00:00+00:00"),
        )
    export = local_server.get("/accounting/export")
    assert export.content == (
        'reference,amount_cents,currency,booked_at\r\n'
        '"Účto, ""A""",101,EUR,2026-12-01T10:00:00+00:00\r\n'
    ).encode()


def test_payment_and_order_state_roll_back_when_booking_fails(shop, local_server):
    customer = local_server.post(
        "/customers",
        json={"name": "Ada", "email": "rollback@example.test"},
    ).json()
    product = local_server.post(
        "/products",
        json={"name": "Pen", "price_cents": 100, "currency": "EUR"},
    ).json()
    stock = local_server.put(f"/stock/{product['id']}", json={"quantity": 3})
    assert stock.status_code == 200
    order_response = local_server.post("/orders", json={
        "customer_id": customer["id"],
        "items": [{"product_id": product["id"], "quantity": 2}],
    })
    assert order_response.status_code == 201
    order = order_response.json()

    # Prebook the reference to force a unique constraint failure.
    with sqlite3.connect(shop / DATABASE) as db:
        db.execute(
            """
            INSERT INTO accounting_entries (reference, amount_cents, currency, booked_at)
            VALUES (?, ?, ?, ?)
            """,
            (order["reference"], 200, "EUR", "2026-12-01T10:00:00+00:00"),
        )
    path = f"/orders/{order['id']}/payments"
    card = {"method": "card", "card_number": "4242424242424242"}
    assert local_server.post(path, json=card, headers={"Connection": "close"}).status_code == 500
    assert local_server.get(path).json() == []
    assert local_server.get(f"/orders/{order['id']}").json() == order
    assert local_server.get(f"/stock/{product['id']}").json()["quantity"] == 1

    with sqlite3.connect(shop / DATABASE) as db:
        db.execute("DELETE FROM accounting_entries WHERE reference = ?", (order["reference"],))
    retry = local_server.post(path, json=card)
    assert retry.status_code == 201
    assert local_server.get(path).json() == [retry.json()]


def test_unicode_customer_round_trip_and_email_uniqueness(local_server):
    record = {"name": "Žofia Čierna", "email": "zofia@example.test"}
    created = local_server.post("/customers", json=record)
    assert created.status_code == 201
    assert created.json() == {"id": 1, **record}

    duplicate = local_server.post("/customers", json={**record, "name": "Duplicate"})
    assert duplicate.status_code == 409
    assert duplicate.content == b'{"error":"email_taken"}'

    fetched = local_server.get("/customers/1")
    assert fetched.status_code == 200
    assert fetched.content == created.content


def test_declined_payment_never_appears_in_export(local_server):
    customer = local_server.post(
        "/customers",
        json={"name": "Ada", "email": "declined@example.test"},
    ).json()
    product = local_server.post(
        "/products",
        json={"name": "Pen", "price_cents": 100, "currency": "EUR"},
    ).json()
    assert local_server.put(
        f"/stock/{product['id']}",
        json={"quantity": 1},
    ).status_code == 200
    order_response = local_server.post("/orders", json={
        "customer_id": customer["id"],
        "items": [{"product_id": product["id"], "quantity": 1}],
    })
    assert order_response.status_code == 201
    order = order_response.json()

    declined = local_server.post(f"/orders/{order['id']}/payments", json={
        "method": "card", "card_number": "4000000000000002",
    })
    assert declined.status_code == 402
    assert declined.content == b'{"error":"card_declined"}'
    assert local_server.get("/accounting/entries").content == b"[]"
    assert local_server.get("/accounting/export").content == (
        b"reference,amount_cents,currency,booked_at\r\n"
    )


def test_idempotent_migration_preserves_foreign_key_relationships(shop):
    run_script(shop, "migrate")
    run_script(shop, "seed")
    run_script(shop, "migrate")
    assert shop_rows(shop, "PRAGMA foreign_key_check") == []
    assert shop_rows(
        shop,
        "SELECT products.name, quantity FROM stock_levels JOIN products ON products.id = product_id",
    ) == [("Demo notebook", 25)]
