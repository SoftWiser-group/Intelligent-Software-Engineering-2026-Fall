from rules import can_book, seats_left


def test_booking_start():
    assert can_book(9) is True


def test_booking_capacity():
    assert seats_left(8, 3) == 5
