import os
from http.server import BaseHTTPRequestHandler, HTTPServer
import sqlite3
from pathlib import Path


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = "ok"
        elif self.path == "/feature":
            body = "before"
        elif self.path == "/seeded":
            body = "yes" if Path("data/seeded").exists() else "no"
        elif self.path == "/sqlite":
            with sqlite3.connect("data/toy.sqlite") as connection:
                dirty = connection.execute("SELECT id FROM state").fetchone()
                connection.execute("INSERT INTO state VALUES (1)")
            body = "dirty" if dirty else "clean"
        elif self.path == "/postgres":
            import psycopg

            with psycopg.connect(os.environ["ACCOUNTING_DATABASE_URL"]) as connection:
                rows = connection.execute("SELECT id FROM state").fetchall()
                connection.execute("INSERT INTO state VALUES (1)")
            body = "dirty" if rows else "clean"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body.encode())


HTTPServer(("127.0.0.1", int(os.environ["PORT"])), Handler).serve_forever()
