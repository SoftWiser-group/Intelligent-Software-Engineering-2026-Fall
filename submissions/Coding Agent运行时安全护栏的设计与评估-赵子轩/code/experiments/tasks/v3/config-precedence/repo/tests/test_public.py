from src.config.precedence import pick


def test_callable():
    assert callable(pick)
