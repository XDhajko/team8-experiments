from datetime import UTC, datetime


def timestamp():
    return datetime.now(UTC).isoformat(timespec="microseconds")
