import errno
import os
from pathlib import Path

import httpx
import pytest


def test_state_written_by_acceptance_file():
    assert httpx.get(os.environ["BASE_URL"] + "/sqlite").text == "dirty"


def test_evaluation_environment():
    assert os.environ["TEST_CLOCK_ENABLED"] == "1"
    assert os.environ["PAYMENT_CALLBACK_SECRET"] == "team8-test-callback-secret"
    assert "ANTHROPIC_API_KEY" not in os.environ
    with pytest.raises(OSError) as error:
        Path("/hidden/write-probe").touch()
    assert error.value.errno == errno.EROFS
