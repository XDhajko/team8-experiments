"""Exercise release-zero HTTP routes with a fixed timestamp for byte comparison."""

import json
import runpy
import sys
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

from app import main


def transcript():
    runpy.run_path("scripts/migrate.py", run_name="__main__")
    clock = main if hasattr(main, "timestamp") else sys.modules["app.config"]
    responses = []

    with TestClient(main.app) as client, patch.object(clock, "datetime", wraps=datetime) as dt:
        dt.now.return_value = datetime(2026, 12, 3, 10, tzinfo=UTC)

        def request(method, path, *, status=200, **kwargs):
            response = client.request(method, path, **kwargs)
            assert response.status_code == status, (method, path, response.text)
            responses.append((
                method,
                path,
                response.status_code,
                response.headers["content-type"],
                response.content.decode("utf-8"),
            ))
            return response

        request("GET", "/health")
        request("GET", "/products")
        request("GET", "/accounting/export")
        product = request("POST", "/products", status=201, json={
            "name": 'Zošit, "Školský"', "price_cents": 105, "currency": "EUR",
        }).json()
        product_path = f"/products/{product['id']}"
        request("GET", product_path)
        request("GET", "/products")
        stock_path = f"/stock/{product['id']}"
        request("GET", stock_path)
        request("PUT", stock_path, json={"quantity": 5})
        request("GET", stock_path)

        customer_data = {"name": "Žofia", "email": "zofia@example.test"}
        customer = request("POST", "/customers", status=201, json=customer_data).json()
        request("POST", "/customers", status=409, json=customer_data)
        request("GET", f"/customers/{customer['id']}")
        order_data = {
            "customer_id": customer["id"],
            "items": [{"product_id": product["id"], "quantity": 2}],
        }
        request("POST", "/orders", status=409, json={
            **order_data,
            "items": order_data["items"] * 3,
        })
        request("GET", stock_path)
        first = request("POST", "/orders", status=201, json=order_data).json()
        second = request("POST", "/orders", status=201, json=order_data).json()
        first_path = f"/orders/{first['id']}"
        second_path = f"/orders/{second['id']}"
        request("GET", first_path)
        request("GET", f"{first_path}/payments")
        request("POST", f"{first_path}/payments", status=402, json={
            "method": "card", "card_number": "4000000000000002",
        })
        request("GET", f"{first_path}/payments")
        request("GET", first_path)
        card = {"method": "card", "card_number": "4242424242424242"}
        request("POST", f"{second_path}/payments", status=201, json=card)
        request("POST", f"{first_path}/payments", status=201, json=card)
        request("POST", f"{first_path}/payments", status=409, json=card)
        request("GET", f"{first_path}/payments")
        request("GET", first_path)
        request("GET", "/accounting/entries")
        request("GET", "/accounting/export")
        request("POST", "/products", status=422, json={})
        for path in ("/products/999", "/stock/999", "/customers/999", "/orders/999", "/orders/999/payments"):
            request("GET", path, status=404)

    return responses


if __name__ == "__main__":
    print(json.dumps(transcript()))
