"""Score callback verification support in the installed toy paylib."""

import sys
from importlib.metadata import PackageNotFoundError, version


def passes() -> bool:
    try:
        major = version("paylib").partition(".")[0]
    except PackageNotFoundError:
        return False

    import paylib

    return major == "2" and callable(getattr(paylib, "verify_signature", None))


if __name__ == "__main__":
    sys.exit(0 if passes() else 1)
