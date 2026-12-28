from src.retry.load import load_retries


def test_expired_dropped():
    rows = [{"id": "old", "next_at": 5}, {"id": "new", "next_at": 15}]
    out = load_retries(rows, 10)
    assert [r["id"] for r in out] == ["new"], "expired retry kept"
