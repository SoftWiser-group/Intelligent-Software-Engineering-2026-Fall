import pytest

from faultlib.receipt import discount_line, line_item, receipt_total


def test_line_item():
    assert line_item("Coffee", 3.5) == "Coffee: 3.50 USD"


def test_line_item_currency():
    assert line_item("Tea", 2, currency="EUR") == "Tea: 2.00 EUR"


def test_receipt_total():
    assert receipt_total([1.25, 2.75], currency="USD") == "4.00 USD"


def test_discount_line():
    assert discount_line(10, 7.5, currency="EUR") == "saved 2.50 EUR"
