import pytest

from faultlib.invoice import invoice_total, line_total


def test_line_total_without_discount():
    assert line_total(100, "DE") == pytest.approx(119.0)


def test_member_discount_stacks():
    assert line_total(100, "DE", percent=10, member=True) == pytest.approx(101.15)


def test_invoice_total_mixed_lines():
    lines = [
        {"amount": 100, "country": "DE"},
        {"amount": 100, "country": "US", "percent": 20, "member": True},
    ]
    assert invoice_total(lines) == pytest.approx(199.25)
