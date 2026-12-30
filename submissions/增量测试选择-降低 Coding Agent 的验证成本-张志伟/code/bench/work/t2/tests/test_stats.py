import pytest

from faultlib.stats import moving_average, normalize_scores


@pytest.mark.parametrize(
    "values,window,expected",
    [([1, 2, 3, 4, 5], 2, [1.5, 2.5, 3.5, 4.5]),
     ([2, 4, 6, 8], 2, [3.0, 5.0, 7.0]),
     ([1, 2, 3], 3, [2.0]),
     ([5], 1, [5.0]),
     ([1, 2], 3, [])],
)
def test_moving_average(values, window, expected):
    assert moving_average(values, window) == pytest.approx(expected)


def test_moving_average_rejects_zero_window():
    with pytest.raises(ValueError):
        moving_average([1, 2], 0)


@pytest.mark.parametrize(
    "values,expected",
    [([1, 2, 3], [0.0, 0.5, 1.0]), ([5, 5], [0.0, 0.0]), ([-2, 2], [0.0, 1.0])],
)
def test_normalize_scores(values, expected):
    assert normalize_scores(values) == pytest.approx(expected)


def test_normalize_scores_empty():
    assert normalize_scores([]) == []
