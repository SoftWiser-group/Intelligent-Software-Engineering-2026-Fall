import pytest

from faultlib.api import build_url, paginate, validate_query


@pytest.mark.parametrize(
    "items,page,size,expected",
    [([1, 2, 3, 4, 5], 1, 2, [1, 2]), ([1, 2, 3, 4, 5], 2, 2, [3, 4]),
     ([1, 2, 3, 4, 5], 3, 2, [5]), ([1, 2, 3, 4], 2, 2, [3, 4]),
     ([], 1, 5, []), ([1, 2, 3], 1, 10, [1, 2, 3])],
)
def test_paginate(items, page, size, expected):
    assert paginate(items, page, size) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [("  hello ", "hello"), ("ab", "ab"), ("x" * 64, "x" * 64), ("  a b  ", "a b")],
)
def test_validate_query(raw, expected):
    assert validate_query(raw) == expected


@pytest.mark.parametrize(
    "base,params,expected",
    [("https://x.test/a", {"b": 2, "a": 1}, "https://x.test/a?a=1&b=2"),
     ("https://x.test/a", {"a": None}, "https://x.test/a"),
     ("http://x.test", {}, "http://x.test"), ("https://x.test", {"q": "a b"}, "https://x.test?q=a+b")],
)
def test_build_url(base, params, expected):
    assert build_url(base, params) == expected


def test_paginate_rejects_zero_page():
    with pytest.raises(ValueError):
        paginate([1], 0, 1)


def test_validate_query_rejects_short():
    with pytest.raises(ValueError):
        validate_query("a")
