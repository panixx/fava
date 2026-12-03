from __future__ import annotations

from datetime import date

import pytest

from fava.ext.recurring_cashflow import _FREQUENCIES
from fava.ext.recurring_cashflow import _next_occurrence


@pytest.mark.parametrize(
    ("frequency", "expected"),
    [
        ("weekly", date(2026, 1, 8)),
        ("biweekly", date(2026, 1, 15)),
        ("monthly", date(2026, 2, 28)),
        ("bimonthly", date(2026, 3, 31)),
        ("quarterly", date(2026, 4, 30)),
        ("semiannual", date(2026, 7, 31)),
        ("annual", date(2027, 1, 31)),
        ("yearly", date(2027, 1, 31)),
    ],
)
def test_next_occurrence(frequency: str, expected: date) -> None:
    assert _next_occurrence(date(2026, 1, 31), frequency, 31) == expected


def test_original_frequency_names_remain_supported() -> None:
    assert {"weekly", "monthly", "yearly"}.issubset(_FREQUENCIES)
