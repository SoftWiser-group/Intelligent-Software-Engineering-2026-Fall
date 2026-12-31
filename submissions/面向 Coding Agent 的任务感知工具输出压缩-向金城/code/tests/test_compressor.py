"""Boundary tests for the original compressor, separate from the three faulty examples."""

import pytest

from compressor import FailureLog, tokens, words
from experiment import FIXTURES, collect, load_log, paired


@pytest.fixture()
def log():
    return load_log(FIXTURES / "order1.txt")


def test_split():
    assert words("修复 test_SHIPPING_threshold，shipping") == {"shipping", "threshold"}


def test_normalize_and_preserve(log):
    other = FailureLog.parse(log.raw.replace("\n", "\r\n") + "\r\n", 1)
    assert other == log
    assert all(b in log.raw for b in log.blocks)
    assert [tokens(log.full()), tokens(log.show([1, 2, 3])), tokens(log.show([]))] == [250, 159, 28]


@pytest.mark.parametrize(
    "query,ids,size",
    [
        ("shipping", [3], 69),
        ("coupon", [2], 79),
        ("reward", [1], 69),
        ("运费", [], 28),
        ("shipping reward", [1], 69),
    ],
)
def test_first_message(log, query, ids, size):
    msg, chosen = log.select(query)
    assert (chosen, tokens(msg)) == (ids, size)
    for i, name in enumerate(log.names, 1):
        assert name in msg
        assert (log.blocks[i - 1] in msg) == (i in ids)


def test_cache_retrieval(log):
    msg, ids = log.select("shipping", method="fixed")
    assert ids == [1] and "[3] test_shipping_threshold" in msg
    assert log.read(3) == "[3] " + log.blocks[2]
    assert tokens(msg) + tokens(log.read(3)) == 116


@pytest.mark.parametrize("n", [-1, 0, 4])
def test_invalid_read(log, n):
    with pytest.raises(ValueError):
        log.read(n)


def test_bad_method(log):
    with pytest.raises(ValueError):
        log.select("shipping", method="unrecognized")


def test_budget_boundaries(log):
    assert log.select("shipping", 27)[0] == log.full()  # directory would exceed cap
    assert log.select("shipping", 28)[1] == []
    assert log.select("shipping", 68)[1] == []
    assert log.select("shipping", 69)[1] == [3]
    assert log.select("reward shipping", 109)[1] == [1]
    assert log.select("reward shipping", 110)[1] == [1, 3]
    assert log.select("coupon shipping", 119)[1] == [2]
    assert log.select("coupon shipping", 120)[1] == [2, 3]


@pytest.mark.parametrize(
    "output,rc",
    [("3 passed", 0), ("collection error", 2), ("unrecognized trace", 1), ("1 error", 1)],
)
def test_fallback(output, rc):
    result = FailureLog.parse(output, rc)
    assert result.select("any")[0] == f"exit={rc}\n{output}"


def test_partial_parse_falls_back(log):
    changed = log.raw.replace("3 failed in", "4 failed in")
    case = FailureLog.parse(changed, 1)
    assert case.select("shipping")[0] == case.full()


def test_all_orders():
    rows, report = paired(collect())
    assert len(rows) == 108
    assert [r["hits"] for r in report["summary"].values()] == [6, 18, 6, 9, 6, 0]
    assert all(r["first_tokens"] <= 80 for r in rows)
