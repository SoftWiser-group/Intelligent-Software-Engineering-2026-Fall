from src.state.load import load_states


def test_callable():
    assert callable(load_states)
