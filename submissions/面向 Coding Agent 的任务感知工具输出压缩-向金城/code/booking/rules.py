"""Four independent, deliberately incorrect rules for a second pytest case."""


def can_book(hour):
    return hour > 9


def seats_left(capacity, reserved):
    return capacity - reserved + 1


def service_fee(days_left):
    return 0 if days_left > 2 else 10


def money_back(paid, fee):
    return paid + fee
