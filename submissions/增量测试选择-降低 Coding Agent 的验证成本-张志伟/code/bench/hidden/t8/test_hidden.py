from faultlib.cache import clear_cache, parse_duration


def test_minutes_after_seconds():
    clear_cache()
    assert parse_duration("5", "s") == 5.0
    assert parse_duration("5", "m") == 300.0


def test_hours_after_seconds():
    clear_cache()
    assert parse_duration("2", "s") == 2.0
    assert parse_duration("2", "h") == 7200.0


def test_float_text_units_are_independent():
    clear_cache()
    assert parse_duration("2.5", "s") == 2.5
    assert parse_duration("2.5", "m") == 150.0
