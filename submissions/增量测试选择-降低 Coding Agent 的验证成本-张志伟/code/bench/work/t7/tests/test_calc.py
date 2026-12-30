import pytest

from faultlib.calc import clamp, mean, median, percentile, stdev


@pytest.mark.parametrize(
    "values,expected",
    [([], 0.0), ([5], 5.0), ([-1, 1], 0.0), ([1, 2, 3], 2.0), ([2, 4, 6, 8], 5.0),
     ([0.5, 1.5], 1.0), ([10], 10.0), ([-2, -4], -3.0)],
)
def test_mean(values, expected):
    assert mean(values) == pytest.approx(expected)


@pytest.mark.parametrize(
    "values,expected",
    [([], 0.0), ([3], 3.0), ([1, 9], 5.0), ([1, 2, 3], 2.0), ([4, 1, 3, 2], 2.5)],
)
def test_median(values, expected):
    assert median(values) == pytest.approx(expected)


@pytest.mark.parametrize(
    "values,expected",
    [([], 0.0), ([7], 0.0), ([2, 4, 4, 4, 5, 5, 7, 9], 2.13809)],
)
def test_stdev(values, expected):
    assert stdev(values) == pytest.approx(expected, abs=1e-4)


@pytest.mark.parametrize(
    "values,p,expected",
    [([], 50, 0.0), ([1, 2, 3, 4], 50, 2.5), ([1, 2, 3, 4], 0, 1.0), ([1, 2, 3, 4], 100, 4.0)],
)
def test_percentile(values, p, expected):
    assert percentile(values, p) == pytest.approx(expected)


@pytest.mark.parametrize(
    "value,low,high,expected",
    [(5, 0, 10, 5), (-1, 0, 10, 0), (11, 0, 10, 10), (3.5, 3.5, 3.5, 3.5)],
)
def test_clamp(value, low, high, expected):
    assert clamp(value, low, high) == expected


def test_percentile_rejects_out_of_range():
    with pytest.raises(ValueError):
        percentile([1, 2], 101)


def test_clamp_rejects_inverted_bounds():
    with pytest.raises(ValueError):
        clamp(1, 5, 2)
