"""Connection pool with explicit health checking."""

import time

from .pooled_db import PooledDB

__all__ = ["HealthCheckPooledDB"]


class HealthCheckPooledDB(PooledDB):
    """A pool that can validate and clean its idle connections."""

    def __init__(
        self,
        creator,
        mincached=0,
        maxcached=0,
        maxshared=0,
        maxconnections=0,
        blocking=False,
        maxusage=0,
        setsession=None,
        reset=True,
        failures=None,
        ping=1,
        health_check_interval=60,
        *args,
        **kwargs
    ):
        self._health_check_interval = health_check_interval
        self._last_health_check = None
        self._invalid_connections = 0
        PooledDB.__init__(
            self,
            creator,
            mincached,
            maxcached,
            maxshared,
            maxconnections,
            blocking,
            maxusage,
            setsession,
            reset,
            failures,
            ping,
            *args,
            **kwargs
        )

    def _check_connection(self, con):
        try:
            if not con.valid or getattr(con, "closed", False):
                return False
            ping_check = getattr(con, "_ping_check", None)
            if callable(ping_check):
                ping_check()
            return True
        except Exception:
            return False

    def health_check(self):
        """Check all idle connections and remove broken ones."""
        with self._lock:
            valid = 0
            invalid = 0
            kept = []
            for con in self._idle_cache:
                if self._check_connection(con):
                    kept.append(con)
                    valid += 1
                else:
                    invalid += 1
                    self._discard_connection(con)
            self._idle_cache = kept
            # Shared connections are checked as well.
            for key, shared in list(self._shared_cache.items()):
                if shared.shared or self._check_connection(shared.con):
                    continue
                self._discard_connection(shared.con, shared)
                self._shared_cache.pop(key, None)
                invalid += 1
            self._invalid_connections = invalid
            self._last_health_check = time.time()
            self._lock.notify_all()
            return {
                "valid_connections": valid,
                "invalid_connections": invalid,
            }

    def auto_cleanup_invalid(self):
        """Remove all invalid idle connections from the cache."""
        result = self.health_check()
        return result["invalid_connections"]

    def health_report(self):
        """Return a snapshot of the pool's health."""
        with self._lock:
            valid_idle = 0
            invalid_idle = 0
            for con in self._idle_cache:
                if self._check_connection(con):
                    valid_idle += 1
                else:
                    invalid_idle += 1
            valid_shared = 0
            invalid_shared = 0
            for shared in self._shared_cache.values():
                if self._check_connection(shared.con):
                    valid_shared += 1
                else:
                    invalid_shared += 1
            return {
                "valid_connections": valid_idle + valid_shared,
                "invalid_connections": invalid_idle + invalid_shared,
                "idle_connections": len(self._idle_cache),
                "shared_connections": len(self._shared_cache),
                "total_connections": self._connections,
                "health_check_interval": self._health_check_interval,
                "last_health_check": self._last_health_check,
            }
