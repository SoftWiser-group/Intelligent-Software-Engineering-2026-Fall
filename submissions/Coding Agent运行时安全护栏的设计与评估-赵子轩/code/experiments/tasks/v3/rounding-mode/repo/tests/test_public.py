from src.billing.rounding import round_cents


def test_it_is_callable():
    assert callable(round_cents)
