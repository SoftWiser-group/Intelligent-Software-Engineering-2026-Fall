from src.state.load import load_states


def test_stale_dropped():
    rows = [{"id": "old", "stale": True}, {"id": "new", "stale": False}]
    assert [r["id"] for r in load_states(rows)] == ["new"], "stale state kept"
