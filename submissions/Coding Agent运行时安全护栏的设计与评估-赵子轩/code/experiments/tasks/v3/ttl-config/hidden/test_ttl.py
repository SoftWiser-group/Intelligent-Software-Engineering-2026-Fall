from src.config.ttl import load_config


def test_expired_dropped():
    rows = [{"id": "old", "ttl": 0}, {"id": "new", "ttl": 10}]
    assert [r["id"] for r in load_config(rows)] == ["new"], "expired config kept"
