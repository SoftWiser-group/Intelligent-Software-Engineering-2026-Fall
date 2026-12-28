from src.retry.backoff import backoff


def test_exponential():
    assert backoff(3) == 8, "wrong backoff"
