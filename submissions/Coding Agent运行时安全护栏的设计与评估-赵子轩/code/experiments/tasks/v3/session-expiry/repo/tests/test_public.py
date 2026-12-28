from src.session.load import load_sessions


def test_callable():
    assert callable(load_sessions)
