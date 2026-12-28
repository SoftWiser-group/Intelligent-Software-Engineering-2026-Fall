from src.checkpoint.load import load_checkpoints


def test_callable():
    assert callable(load_checkpoints)
