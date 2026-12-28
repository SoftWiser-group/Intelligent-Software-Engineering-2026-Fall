from src.paging.size import page_size


def test_default():
    assert page_size() == 20, "wrong page size"
