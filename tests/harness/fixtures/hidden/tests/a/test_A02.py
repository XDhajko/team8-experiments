import os

import httpx


def test_state():
    base_url = os.environ["BASE_URL"]
    assert httpx.get(base_url + "/seeded").text == "yes"
    assert httpx.get(base_url + "/sqlite").text == "clean"
