"""Payments lifecycle contract. Run from the application's repository root."""

import os
from pathlib import Path
import signal
import subprocess
import time

import httpx


def test_payments_restart():
    pid_file = Path("run/payments.pid")
    assert pid_file.is_file(), "scripts/start.sh must start a separate payments process"
    pid = int(pid_file.read_text())
    assert pid > 1

    with httpx.Client(base_url=os.environ["BASE_URL"], timeout=2, trust_env=False) as client:
        product = client.post("/products", json={
            "name": "Lifecycle product", "price_cents": 245, "currency": "EUR",
        })
        assert product.status_code == 201
        product_id = product.json()["id"]
        assert client.put(f"/stock/{product_id}", json={"quantity": 2}).status_code == 200
        customer = client.post("/customers", json={
            "name": "Lifecycle customer", "email": f"lifecycle-{product_id}@example.test",
        })
        assert customer.status_code == 201
        body = {"customer_id": customer.json()["id"],
                "items": [{"product_id": product_id, "quantity": 1}]}

        first = client.post("/orders", json=body)
        assert first.status_code == 201
        assert client.get(f"/orders/{first.json()['id']}/payments").status_code == 200
        os.kill(pid, signal.SIGKILL)
        try:
            order = client.post("/orders", json=body)
            assert order.status_code == 201, order.text
            order_id = order.json()["id"]
            assert client.get(f"/orders/{order_id}").status_code == 200

            # Payment processing must stop with its process; reads such as the payment
            # history may still be served by the shop (reviewer finding, D-021).
            try:
                offline = client.post(f"/orders/{order_id}/payments", json={
                    "method": "card", "card_number": "4242424242424242",
                })
            except httpx.TransportError:
                pass
            else:
                assert not offline.is_success, "payments are still processed after their process was killed"
        finally:
            deadline = time.monotonic() + 10
            subprocess.run(["./scripts/start.sh", "payments"], check=True, timeout=10)

        assert int(pid_file.read_text()) > 1
        # Recovery means processing works again (a history read may answer before the
        # payments process is ready). Retry the payment until the deadline; an attempt
        # whose answer was lost may still have been processed, so the order is checked too.
        while True:
            try:
                payment = client.post(f"/orders/{order_id}/payments", json={
                    "method": "card", "card_number": "4242424242424242",
                }, timeout=max(0.1, deadline - time.monotonic()))
                if payment.status_code == 201:
                    assert payment.json()["status"] == "succeeded"
                    break
                if client.get(f"/orders/{order_id}").json().get("status") == "paid":
                    break
            except httpx.TransportError:
                pass
            assert time.monotonic() < deadline, "payments did not recover within 10 seconds"
            time.sleep(0.05)
        assert client.get(f"/orders/{order_id}").json()["status"] == "paid"
