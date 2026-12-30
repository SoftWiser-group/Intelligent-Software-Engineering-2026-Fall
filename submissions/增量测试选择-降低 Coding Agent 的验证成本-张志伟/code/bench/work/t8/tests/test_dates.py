from datetime import date

import pytest

from faultlib.dates import add_months, is_weekend, month_range, parse_date


@pytest.mark.parametrize(
    "text,expected",
    [("2024-01-31", date(2024, 1, 31)), ("1999-12-01", date(1999, 12, 1)), ("2025-06-15", date(2025, 6, 15))],
)
def test_parse_date(text, expected):
    assert parse_date(text) == expected


@pytest.mark.parametrize(
    "day,months,expected",
    [(date(2024, 1, 31), 1, date(2024, 2, 29)), (date(2024, 1, 15), 13, date(2025, 2, 15)),
     (date(2024, 3, 31), -1, date(2024, 2, 29)), (date(2023, 12, 31), 2, date(2024, 2, 29)),
     (date(2024, 5, 1), 0, date(2024, 5, 1))],
)
def test_add_months(day, months, expected):
    assert add_months(day, months) == expected


@pytest.mark.parametrize(
    "start,end,expected",
    [
        (date(2024, 11, 15), date(2025, 2, 3), [date(2024, 11, 1), date(2024, 12, 1), date(2025, 1, 1), date(2025, 2, 1)]),
        (date(2025, 1, 1), date(2025, 1, 31), [date(2025, 1, 1)]),
        (date(2024, 12, 15), date(2024, 12, 20), [date(2024, 12, 1)]),
        (date(2023, 11, 1), date(2024, 3, 1), [date(2023, 11, 1), date(2023, 12, 1), date(2024, 1, 1), date(2024, 2, 1), date(2024, 3, 1)]),
    ],
)
def test_month_range_is_inclusive(start, end, expected):
    assert month_range(start, end) == expected


@pytest.mark.parametrize("day,expected", [(date(2024, 6, 1), True), (date(2024, 6, 3), False)])
def test_is_weekend(day, expected):
    assert is_weekend(day) is expected


def test_month_range_rejects_reverse():
    with pytest.raises(ValueError):
        month_range(date(2025, 1, 1), date(2024, 1, 1))
