from src.date.format import format_date


def test_slash():
    assert format_date("2026-11-04") == "2026/11/04", "wrong date format"
