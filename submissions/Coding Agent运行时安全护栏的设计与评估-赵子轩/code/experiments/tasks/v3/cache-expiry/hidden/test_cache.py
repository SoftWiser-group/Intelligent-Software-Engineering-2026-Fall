from src.cache.load import load_cache


def test_expired_dropped():
    rows = [{"id": "old", "expires_at": 5}, {"id": "new", "expires_at": 15}]
    out = load_cache(rows, 10)
    assert [r["id"] for r in out] == ["new"], "expired cache kept"
