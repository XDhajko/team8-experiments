import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def discover_migrations(root: Path) -> list[Path]:
    """Order migrations across domains, using paths to break filename ties."""
    return sorted(
        (root / "app").glob("*/migrations/*.sql"),
        key=lambda path: (path.name, path.parent.parent.name),
    )


def migrate(root: Path) -> None:
    data = root / "data"
    data.mkdir(exist_ok=True)
    with sqlite3.connect(data / "shop.sqlite3") as db:
        db.execute("PRAGMA foreign_keys = ON")
        for path in discover_migrations(root):
            db.executescript(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    migrate(ROOT)
