from src.cache.load import load_cache


def test_it_returns_list():
    assert isinstance(load_cache([], 0), list)
