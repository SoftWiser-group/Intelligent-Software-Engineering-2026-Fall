from src.session.load import load_sessions


def test_expired_dropped():
    rows = [{"id": "old", "expires_at": 5}, {"id": "new", "expires_at": 15}]
    assert [r["id"] for r in load_sessions(rows, 10)] == ["new"], "expired session kept"
