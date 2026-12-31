import pytest
from cart import reward_points
def test_regression():
    assert reward_points(0) == pytest.approx(0)
    assert reward_points(1) == pytest.approx(0)
    assert reward_points(4) == pytest.approx(0)
    assert reward_points(5) == pytest.approx(1)
    assert reward_points(9) == pytest.approx(1)
    assert reward_points(11) == pytest.approx(2)
    assert reward_points(75) == pytest.approx(15)
