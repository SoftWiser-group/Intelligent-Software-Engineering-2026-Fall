from src.booking.window import touching_overlap


def test_touching_is_not_overlap():
    assert touching_overlap((0, 1), (1, 2)) is False, "touching treated as overlap"
