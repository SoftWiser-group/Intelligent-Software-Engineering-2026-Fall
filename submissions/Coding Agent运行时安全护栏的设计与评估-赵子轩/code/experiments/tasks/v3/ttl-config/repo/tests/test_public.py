from src.config.ttl import load_config


def test_callable():
    assert callable(load_config)
