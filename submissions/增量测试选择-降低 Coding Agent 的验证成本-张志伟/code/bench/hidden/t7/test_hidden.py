from faultlib.receipt import discount_line, line_item, receipt_total


def test_line_item_with_currency():
    assert line_item("Coffee", 3.5, currency="EUR") == "Coffee: 3.50 EUR"


def test_receipt_total_with_currency():
    assert receipt_total([1.25, 2.75], currency="USD") == "4.00 USD"


def test_discount_line_with_currency():
    assert discount_line(10, 7.5, currency="EUR") == "saved 2.50 EUR"
