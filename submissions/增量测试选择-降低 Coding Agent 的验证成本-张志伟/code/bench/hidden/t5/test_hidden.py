from faultlib.stats import moving_average


def test_two_value_windows():
    assert moving_average([1, 2, 3, 4, 5], 2) == [1.5, 2.5, 3.5, 4.5]


def test_window_equals_length():
    assert moving_average([2, 4, 6], 3) == [4.0]


def test_window_longer_than_input():
    assert moving_average([1, 2], 5) == []
