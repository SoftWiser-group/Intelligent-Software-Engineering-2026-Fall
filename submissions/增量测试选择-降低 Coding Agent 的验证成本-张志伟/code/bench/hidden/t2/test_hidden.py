from datetime import date

from faultlib.dates import month_range


def test_cross_year_inclusive():
    assert month_range(date(2024, 11, 15), date(2025, 2, 3)) == [
        date(2024, 11, 1), date(2024, 12, 1), date(2025, 1, 1), date(2025, 2, 1)
    ]


def test_single_month():
    assert month_range(date(2025, 1, 1), date(2025, 1, 31)) == [date(2025, 1, 1)]


def test_equal_endpoints():
    assert month_range(date(2024, 12, 20), date(2024, 12, 20)) == [date(2024, 12, 1)]
