import sqlite3
from pathlib import Path

DATABASE = Path(__file__).resolve().parents[1] / "data" / "shop.sqlite3"


def main():
    with sqlite3.connect(DATABASE) as db:
        db.execute("PRAGMA foreign_keys = ON")
        product = db.execute(
            "SELECT id FROM products WHERE name = ? AND price_cents = ? AND currency = ?",
            ("Demo notebook", 450, "EUR"),
        ).fetchone()
        if product is None:
            product_id = db.execute(
                "INSERT INTO products (name, price_cents, currency) VALUES (?, ?, ?)",
                ("Demo notebook", 450, "EUR"),
            ).lastrowid
            db.execute(
                "INSERT INTO stock_levels (product_id, quantity) VALUES (?, ?)",
                (product_id, 25),
            )
        db.execute(
            "INSERT INTO customers (name, email) VALUES (?, ?) ON CONFLICT(email) DO NOTHING",
            ("Demo customer", "demo@example.test"),
        )


if __name__ == "__main__":
    main()
