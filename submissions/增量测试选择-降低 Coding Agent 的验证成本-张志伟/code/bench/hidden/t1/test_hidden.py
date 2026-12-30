from faultlib.calc import mean


def test_empty_is_zero():
    assert mean([]) == 0.0


def test_single_value():
    assert mean([5]) == 5.0


def test_symmetric():
    assert mean([-1, 1]) == 0.0
