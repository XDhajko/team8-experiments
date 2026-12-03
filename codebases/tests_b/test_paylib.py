import hmac
import importlib.util
from datetime import date
from pathlib import Path

import pytest

PAYLIB = Path(__file__).resolve().parents[1] / "paylib"
CARD = "4242424242424242"
DECLINED = "4000000000000002"


def load_library(major):
    path = PAYLIB / f"v{major}" / "paylib.py"
    spec = importlib.util.spec_from_file_location(f"paylib_{major}", path)
    library = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(library)
    return library


def test_v1_uses_positional_decimal_strings_and_result_codes():
    library = load_library(1)
    assert isinstance(library.END_OF_SUPPORT, date)
    assert library.charge(CARD, "12.34", "EUR") == library.OK
    assert library.charge(DECLINED, "12.34", "EUR") == library.CARD_DECLINED
    assert library.charge(CARD, "12.34", "USD") == library.INVALID_CURRENCY
    assert library.charge(CARD, 1234, "EUR") == library.INVALID_AMOUNT
    with pytest.raises(TypeError):
        library.charge(card_number=CARD, amount="12.34", currency="EUR")


def test_v2_uses_keyword_integer_cents_and_exceptions():
    library = load_library(2)
    assert library.charge(card_number=CARD, amount_cents=1234, currency="EUR") is None
    with pytest.raises(TypeError):
        library.charge(CARD, 1234, "EUR")
    with pytest.raises(ValueError):
        library.charge(card_number=CARD, amount_cents="12.34", currency="EUR")
    with pytest.raises(library.CardDeclined):
        library.charge(card_number=DECLINED, amount_cents=1234, currency="EUR")


def test_v2_verifies_signatures_over_raw_callback_bytes():
    library = load_library(2)
    payload = b'{"amount_cents":1234}'
    secret = b"fixture-callback-secret"
    signature = hmac.new(secret, payload, "sha256").hexdigest()
    assert library.verify_signature(payload, signature, secret)
    assert not library.verify_signature(payload + b"\n", signature, secret)
    assert not library.verify_signature(payload, signature, b"different-secret")
    assert not library.verify_signature(payload, "invalid", secret)
