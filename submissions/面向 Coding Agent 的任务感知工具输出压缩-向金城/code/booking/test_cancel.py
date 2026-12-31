from rules import money_back, service_fee


def test_cancel_fee():
    assert service_fee(2) == 0


def test_cancel_refund():
    assert money_back(90, 10) == 80
