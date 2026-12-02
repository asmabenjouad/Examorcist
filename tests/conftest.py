"""Shared test helpers — injected dates, never date.today()."""

from datetime import date, timedelta


# Anchor date used across all tests
BASE_DATE = date(2024, 10, 1)


def d(offset: int) -> date:
    """Return BASE_DATE + offset days. Safe for any offset value."""
    return BASE_DATE + timedelta(days=offset)
