import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = ROOT / "data"
    data.mkdir(exist_ok=True)
    with sqlite3.connect(data / "shop.sqlite3") as db:
        db.execute("PRAGMA foreign_keys = ON")
        for migration in sorted((ROOT / "migrations").glob("*.sql")):
            db.executescript(migration.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
