import pytest

from faultlib.tax import apply_discount, apply_tax, rate_for


@pytest.mark.parametrize(
    "amount,country,expected",
    [(100, "DE", 119.0), (100, "US", 107.0), (50, "JP", 55.0)],
)
def test_apply_tax(amount, country, expected):
    assert apply_tax(amount, country) == pytest.approx(expected)


def test_apply_tax_rejects_negative():
    with pytest.raises(ValueError):
        apply_tax(-1, "DE")


@pytest.mark.parametrize(
    "amount,percent,expected",
    [(100, 10, 90.0), (200, 25, 150.0), (80, 0, 80.0)],
)
def test_apply_discount_without_membership(amount, percent, expected):
    assert apply_discount(amount, percent) == pytest.approx(expected)


def test_apply_discount_rejects_bad_percent():
    with pytest.raises(ValueError):
        apply_discount(100, 101)


def test_unknown_country():
    with pytest.raises(ValueError):
        rate_for("XX")
