import pytest

from faultlib.invoice import invoice_total, line_total


def test_member_discount_is_five_points():
    assert line_total(100, "DE", percent=10, member=True) == pytest.approx(101.15)


def test_member_total_uses_discounted_net():
    assert line_total(100, "US", percent=0, member=True) == pytest.approx(101.65)


def test_mixed_invoice_total():
    lines = [
        {"amount": 100, "country": "DE"},
        {"amount": 100, "country": "US", "percent": 20, "member": True},
    ]
    assert invoice_total(lines) == pytest.approx(199.25)
