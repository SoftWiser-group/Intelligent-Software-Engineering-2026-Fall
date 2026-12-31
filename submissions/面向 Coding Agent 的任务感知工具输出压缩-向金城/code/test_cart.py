from cart import reward_points, coupon_total, shipping_fee


def test_reward_points():
    assert reward_points(50) == 10


def test_coupon_total():
    assert coupon_total(100, 0.2) == 80


def test_shipping_threshold():
    assert shipping_fee(100) == 0
