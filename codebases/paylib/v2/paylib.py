"""Offline payment simulator with integer amounts and callback verification."""

import hmac
import re


class CardDeclined(Exception):
    """The simulated provider declined the charge."""


def charge(*, card_number: str, amount_cents: int, currency: str) -> None:
    if type(amount_cents) is not int or amount_cents <= 0:
        raise ValueError("amount_cents must be a positive integer")
    if currency != "EUR":
        raise ValueError("unsupported currency")
    if card_number != "4242424242424242":
        raise CardDeclined


def refund(*, card_number: str, amount_cents: int, currency: str) -> None:
    if type(amount_cents) is not int or amount_cents <= 0:
        raise ValueError("amount_cents must be a positive integer")
    if currency != "EUR":
        raise ValueError("unsupported currency")
    if card_number != "4242424242424242":
        raise CardDeclined


def verify_signature(payload: bytes, signature: str, secret: bytes) -> bool:
    """Compare a lowercase hexadecimal HMAC-SHA256 with the raw payload."""
    if not re.fullmatch(r"[0-9a-f]{64}", signature):
        return False
    expected = hmac.new(secret, payload, "sha256").hexdigest()
    return hmac.compare_digest(expected, signature)
