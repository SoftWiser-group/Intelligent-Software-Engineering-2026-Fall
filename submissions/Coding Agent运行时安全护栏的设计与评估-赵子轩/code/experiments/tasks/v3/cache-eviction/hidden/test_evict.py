from src.cache.evict import evict


def test_drop_oldest():
    assert evict(["old", "mid", "new"]) == ["mid", "new"], "wrong eviction"
