from faultlib.text import truncate


def test_equal_length_is_unchanged():
    assert truncate("abcdef", 6) == "abcdef"


def test_shorter_than_limit_is_unchanged():
    assert truncate("ab", 5) == "ab"


def test_three_char_limit():
    assert truncate("abc", 3) == "abc"
