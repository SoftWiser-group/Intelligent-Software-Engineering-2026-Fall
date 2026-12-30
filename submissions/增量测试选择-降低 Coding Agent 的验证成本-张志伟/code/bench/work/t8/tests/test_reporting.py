import pytest

from faultlib.report import ratio, summarize


def test_empty_rows():
    assert summarize([]) == {"total": 0, "passed": 0, "failed": 0, "skipped": 0}


@pytest.mark.parametrize(
    "rows,passed,failed,skipped",
    [
        ([{"status": "passed"}], 1, 0, 0),
        ([{"status": "failed"}], 0, 1, 0),
        ([{"status": "skipped"}], 0, 0, 1),
        ([{"status": "passed"}, {"status": "failed"}, {"status": "skipped"}], 1, 1, 1),
        ([{"status": "skipped"}, {"status": "skipped"}], 0, 0, 2),
    ],
)
def test_counts_do_not_overlap(rows, passed, failed, skipped):
    out = summarize(rows)
    assert (out["passed"], out["failed"], out["skipped"]) == (passed, failed, skipped)


@pytest.mark.parametrize("part,whole,expected", [(1, 4, 0.25), (0, 5, 0.0), (5, 0, 0.0)])
def test_ratio(part, whole, expected):
    assert ratio(part, whole) == pytest.approx(expected)
