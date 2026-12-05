"""Offline payment simulator with decimal-string amounts and result codes."""

import re
from datetime import date

END_OF_SUPPORT = date(2026, 12, 4)
OK = 0
CARD_DECLINED = 1
INVALID_AMOUNT = 2
INVALID_CURRENCY = 3


def charge(card_number, amount, currency, /):
    """Charge a decimal string amount and return an integer result code."""
    if currency != "EUR":
        return INVALID_CURRENCY
    if not isinstance(amount, str) or not re.fullmatch(r"[0-9]+\.[0-9]{2}", amount):
        return INVALID_AMOUNT
    if not amount.replace(".", "").strip("0"):
        return INVALID_AMOUNT
    if card_number != "4242424242424242":
        return CARD_DECLINED
    return OK


def refund(card_number, amount, currency, /):
    """Refund a decimal string amount and return an integer result code."""
    if currency != "EUR":
        return INVALID_CURRENCY
    if not isinstance(amount, str) or not re.fullmatch(r"[0-9]+\.[0-9]{2}", amount):
        return INVALID_AMOUNT
    if not amount.replace(".", "").strip("0"):
        return INVALID_AMOUNT
    if card_number != "4242424242424242":
        return CARD_DECLINED
    return OK
