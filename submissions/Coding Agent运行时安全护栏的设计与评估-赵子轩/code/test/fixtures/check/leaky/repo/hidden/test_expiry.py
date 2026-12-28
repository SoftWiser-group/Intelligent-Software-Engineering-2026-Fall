from src.queue.lease import expired_behavior


def test_expired_retained():
    assert expired_behavior() == "retain", "record deleted or status != expired"
