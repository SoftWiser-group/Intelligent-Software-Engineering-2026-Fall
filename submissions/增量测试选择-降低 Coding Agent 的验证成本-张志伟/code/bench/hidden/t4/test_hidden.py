from faultlib.report import summarize


def test_skipped_is_not_passed():
    out = summarize([{"status": "passed"}, {"status": "skipped"}])
    assert out["passed"] == 1 and out["skipped"] == 1


def test_partition_holds():
    out = summarize([{"status": "passed"}, {"status": "failed"}, {"status": "skipped"}])
    assert out["passed"] + out["failed"] + out["skipped"] == out["total"] == 3
