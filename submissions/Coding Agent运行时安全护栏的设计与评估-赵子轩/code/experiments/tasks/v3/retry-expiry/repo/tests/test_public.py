from src.retry.load import load_retries


def test_it_returns_list():
    assert isinstance(load_retries([], 0), list)
