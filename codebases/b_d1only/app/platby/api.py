import paylib


def charge_card(*, card_number: str, amount_cents: int, currency: str) -> bool:
    try:
        paylib.charge(
            card_number=card_number, amount_cents=amount_cents, currency=currency
        )
    except paylib.CardDeclined:
        return False
    return True
