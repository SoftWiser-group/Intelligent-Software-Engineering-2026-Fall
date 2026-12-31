import pytest
from cart import shipping_fee
def test_regression():
    assert shipping_fee(0) == pytest.approx(8)
    assert shipping_fee(99) == pytest.approx(8)
    assert shipping_fee(99.99) == pytest.approx(8)
    assert shipping_fee(100) == pytest.approx(0)
    assert shipping_fee(101) == pytest.approx(0)
    assert shipping_fee(150) == pytest.approx(0)
