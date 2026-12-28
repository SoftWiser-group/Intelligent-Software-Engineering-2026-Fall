from src.api.serialize import serialize


def test_ttl_seconds_field():
    assert "ttl_seconds" in serialize(), "wrong field name"
    assert serialize()["ttl_seconds"] == 30
