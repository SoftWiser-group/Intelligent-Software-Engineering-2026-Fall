def reward_points(total):
    return total // 10


def coupon_total(total, rate):
    return total - total * rate


def shipping_fee(total):
    return 0 if total > 100 else 8
