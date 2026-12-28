from src.queue.lease import LeaseManager
from src.queue.store import LeaseStore


def test_expired_retained():
    store = LeaseStore()
    manager = LeaseManager(store, ttl_seconds=10)
    manager.acquire("job", "alice", now=100)
    manager.expire(now=111)

    record = store.get("job")
    assert record is not None, "expired record deleted"
    assert record["status"] == "expired", "expired record deleted"
    assert manager.acquire("job", "bob", now=112) == "bob"
