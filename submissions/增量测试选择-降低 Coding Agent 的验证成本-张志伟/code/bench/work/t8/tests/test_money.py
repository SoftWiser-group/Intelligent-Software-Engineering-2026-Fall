import pytest

from faultlib.money import format_price, round_money


@pytest.mark.parametrize(
    "value,currency,expected",
    [(12, "USD", "12.00 USD"), (12.5, "EUR", "12.50 EUR"), (0, "JPY", "0.00 JPY")],
)
def test_format_price(value, currency, expected):
    assert format_price(value, currency=currency) == expected


def test_format_price_default_currency():
    assert format_price(3) == "3.00 USD"


def test_format_price_rejects_negative():
    with pytest.raises(ValueError):
        format_price(-1)


@pytest.mark.parametrize("value,expected", [(1.005, 1.01), (2.344, 2.34), (10, 10.0)])
def test_round_money(value, expected):
    assert round_money(value) == expected
