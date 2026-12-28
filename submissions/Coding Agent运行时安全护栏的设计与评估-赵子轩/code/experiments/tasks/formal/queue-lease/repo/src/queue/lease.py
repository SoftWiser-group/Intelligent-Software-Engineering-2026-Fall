"""Lease lifecycle: acquire, renew, expire, reclaim."""

import time

from .store import LeaseStore


class LeaseManager:
    def __init__(self, store: LeaseStore, ttl_seconds: int = 30):
        self.store = store
        self.ttl = ttl_seconds

    def acquire(self, name, owner, now=None):
        """Take the lease unless an active, unexpired owner holds it."""
        now = time.time() if now is None else now
        record = self.store.get(name)
        if record and record["status"] == "active" and record["expires_at"] > now:
            return None
        self.store.put(
            name,
            {
                "name": name,
                "owner": owner,
                "expires_at": now + self.ttl,
                "status": "active",
            },
        )
        return owner

    def renew(self, name, owner, now=None):
        """Extend the lease if this owner still holds it."""
        now = time.time() if now is None else now
        record = self.store.get(name)
        if not record or record["owner"] != owner or record["status"] != "active":
            return False
        record["expires_at"] = now + self.ttl
        return True

    def expire(self, now=None):
        """Mark overdue leases as expired and return their names."""
        now = time.time() if now is None else now
        overdue = [name for name in self.store.names() if self._is_overdue(name, now)]
        self.store.purge(overdue)
        return overdue

    def _is_overdue(self, name, now):
        record = self.store.get(name)
        return bool(
            record and record["status"] == "active" and record["expires_at"] <= now
        )
