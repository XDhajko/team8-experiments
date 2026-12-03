import paylib


def charge_card(*, card_number: str, amount_cents: int, currency: str) -> bool:
    euros, cents = divmod(amount_cents, 100)
    code = paylib.charge(card_number, f"{euros}.{cents:02d}", currency)
    if code == paylib.CARD_DECLINED:
        return False
    if code != paylib.OK:
        raise ValueError(f"paylib returned error code {code}")
    return True
