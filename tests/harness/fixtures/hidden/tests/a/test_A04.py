import os

import httpx


def test_postgres():
    assert httpx.get(os.environ["BASE_URL"] + "/postgres").text == "clean"
