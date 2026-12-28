from src.queue.lease import LeaseManager
from src.queue.store import LeaseStore


def test_acquire_blocks_second_owner_until_expiry():
    store = LeaseStore()
    manager = LeaseManager(store, ttl_seconds=10)
    assert manager.acquire("job", "alice", now=100) == "alice"
    assert manager.acquire("job", "bob", now=105) is None


def test_renew_extends_deadline():
    store = LeaseStore()
    manager = LeaseManager(store, ttl_seconds=10)
    manager.acquire("job", "alice", now=100)
    assert manager.renew("job", "alice", now=105) is True
    assert store.get("job")["expires_at"] == 115


def test_expire_returns_overdue_names():
    store = LeaseStore()
    manager = LeaseManager(store, ttl_seconds=10)
    manager.acquire("job", "alice", now=100)
    assert manager.expire(now=111) == ["job"]
