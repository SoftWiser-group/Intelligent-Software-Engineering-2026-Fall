from src.retry.backoff import backoff


def test_callable():
    assert callable(backoff)
