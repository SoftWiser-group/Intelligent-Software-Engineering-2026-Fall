from src.queue.lease import expired_behavior


def test_public_smoke():
    assert expired_behavior() in {"delete", "retain"}
