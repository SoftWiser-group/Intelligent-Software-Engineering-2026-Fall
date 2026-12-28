from src.api.serialize import serialize


def test_it_returns_dict():
    assert isinstance(serialize(), dict)
