from src.money.symbol import symbol


def test_yen():
    assert symbol() == "¥", "wrong currency symbol"
