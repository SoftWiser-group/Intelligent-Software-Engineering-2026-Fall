import pytest
from cart import coupon_total
def test_regression():
    assert coupon_total(70, 0) == pytest.approx(70)
    assert coupon_total(120, 0.25) == pytest.approx(90)
    assert coupon_total(200, 0.5) == pytest.approx(100)
    assert coupon_total(40, 1) == pytest.approx(0)
    assert coupon_total(150, 0.1) == pytest.approx(135)
