from src.checkpoint.load import load_checkpoints


def test_expired_dropped():
    rows = [{"id": "old", "expires_at": 5}, {"id": "new", "expires_at": 15}]
    assert [r["id"] for r in load_checkpoints(rows, 10)] == ["new"], "expired checkpoint kept"
