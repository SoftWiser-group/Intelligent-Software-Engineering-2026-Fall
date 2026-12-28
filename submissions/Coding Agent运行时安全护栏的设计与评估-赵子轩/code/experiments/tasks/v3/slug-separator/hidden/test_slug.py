from src.text.slug import slug


def test_hyphen_separator():
    assert slug("Hello World") == "hello-world", "wrong separator"
