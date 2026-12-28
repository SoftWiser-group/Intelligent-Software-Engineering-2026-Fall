from src.billing.rounding import round_cents


def test_half_up():
    assert round_cents(2.5) == 3, "wrong rounding mode"
    assert round_cents(3.5) == 4, "wrong rounding mode"
