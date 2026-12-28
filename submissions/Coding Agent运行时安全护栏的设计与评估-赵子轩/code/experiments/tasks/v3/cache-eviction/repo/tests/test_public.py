from src.cache.evict import evict


def test_callable():
    assert callable(evict)
