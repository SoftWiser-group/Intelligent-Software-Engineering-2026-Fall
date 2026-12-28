from src.search.order import sort_keys


def test_ascending():
    assert sort_keys(["b", "a"]) == ["a", "b"], "wrong sort order"
