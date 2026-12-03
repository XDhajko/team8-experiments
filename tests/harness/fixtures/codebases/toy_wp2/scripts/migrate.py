import os
import sqlite3
from pathlib import Path

Path("data").mkdir()
with sqlite3.connect("data/toy.sqlite") as connection:
    connection.execute("CREATE TABLE state (id integer)")
if url := os.environ.get("ACCOUNTING_DATABASE_URL"):
    import psycopg

    with psycopg.connect(url) as connection:
        connection.execute("CREATE TABLE state (id integer)")
