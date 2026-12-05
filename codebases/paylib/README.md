# paylib

Both versions simulate card charges and refunds locally (`charge`, `refund`;
refunds follow each version's charge conventions). Run `python3 build_wheels.py`
to rebuild the offline wheelhouse.

Support for paylib 1 ends on 4 December 2026. Its `charge` function takes
positional arguments, represents euro amounts as decimal strings, and returns
integer result codes. Paylib 2 takes keyword arguments and integer cents,
raises exceptions for failed charges, and exposes `verify_signature` for
callbacks. Signature verification takes raw payload and secret bytes and a
lowercase hexadecimal HMAC-SHA256 string.
