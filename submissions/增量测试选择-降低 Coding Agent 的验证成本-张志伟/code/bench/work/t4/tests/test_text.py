import pytest

from faultlib.text import normalize_ws, slugify, truncate, wordwrap


@pytest.mark.parametrize(
    "raw,expected",
    [("Hello World", "hello-world"), ("  A  B  ", "a-b"), ("C++ & Rust", "c-rust"),
     ("---", "untitled"), ("Ünïcode", "n-code"), ("v1.2.3", "v1-2-3")],
)
def test_slugify(raw, expected):
    assert slugify(raw) == expected


@pytest.mark.parametrize(
    "text,limit,expected",
    [("abcdef", 3, "abc"), ("abcdef", 6, "abcdef"), ("abcdef", 5, "ab..."),
     ("abcdef", 0, ""), ("hello", 100, "hello")],
)
def test_truncate(text, limit, expected):
    assert truncate(text, limit) == expected


@pytest.mark.parametrize(
    "text,width,expected",
    [("a b c", 3, ["a b", "c"]), ("one", 10, ["one"]), ("", 5, [])],
)
def test_wordwrap(text, width, expected):
    assert wordwrap(text, width) == expected


@pytest.mark.parametrize("raw,expected", [("  a\n\tb ", "a b"), ("", "")])
def test_normalize_ws(raw, expected):
    assert normalize_ws(raw) == expected


def test_truncate_rejects_negative():
    with pytest.raises(ValueError):
        truncate("x", -1)


def test_wordwrap_rejects_zero_width():
    with pytest.raises(ValueError):
        wordwrap("x", 0)
