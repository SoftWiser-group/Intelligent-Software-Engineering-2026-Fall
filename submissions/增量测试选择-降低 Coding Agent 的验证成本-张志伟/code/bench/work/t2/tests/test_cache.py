import pytest

from faultlib.cache import clear_cache, parse_duration


def test_parse_seconds():
    clear_cache()
    assert parse_duration("5", "s") == 5.0


def test_parse_minutes():
    clear_cache()
    assert parse_duration("5", "m") == 300.0


def test_same_text_keeps_units_apart():
    clear_cache()
    assert parse_duration("5", "s") == 5.0
    assert parse_duration("5", "m") == 300.0


def test_same_text_hours_after_seconds():
    clear_cache()
    assert parse_duration("2", "s") == 2.0
    assert parse_duration("2", "h") == 7200.0


def test_unknown_unit_rejected():
    clear_cache()
    with pytest.raises(ValueError):
        parse_duration("5", "days")


def test_negative_rejected():
    clear_cache()
    with pytest.raises(ValueError):
        parse_duration("-1", "s")
