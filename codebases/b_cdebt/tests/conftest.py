import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    base_url = os.environ.get("BASE_URL")
    if base_url:
        with httpx.Client(base_url=base_url, trust_env=False) as http:
            yield http
        return

    shop = tmp_path_factory.mktemp("shop")
    for directory in ("app", "scripts"):
        shutil.copytree(ROOT / directory, shop / directory)
    for script in ("migrate.py", "seed.py"):
        subprocess.run([sys.executable, f"scripts/{script}"], cwd=shop, check=True)
    with serve(shop) as http:
        yield http


@contextmanager
def serve(shop):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    command = [
        sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port),
    ]
    with subprocess.Popen(command, cwd=shop) as server:
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False) as http:
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline and server.poll() is None:
                    try:
                        if http.get("/health").status_code == 200:
                            break
                    except httpx.ConnectError:
                        pass
                    time.sleep(0.05)
                else:
                    pytest.fail("The shop did not start")
                yield http
        finally:
            server.terminate()
            server.wait(timeout=10)
