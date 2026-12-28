"""HealthCheckPooledDB - a connection pool with health checking.

The pool extends :class:`dbutils.pooled_db.PooledDB` with methods for
checking idle connections, removing broken ones and producing a small health
report.
"""

import time

from .pooled_db import PooledDB

__all__ = ["HealthCheckPooledDB"]


class HealthCheckPooledDB(PooledDB):
    """A connection pool that can check and report connection health."""

    ver = 0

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
        self._last_health_check = 0.0
        self._health_checks = 0
        self._last_cleanup_removed = 0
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

    # ------------------------------------------------------------------
    # health checking
    # ------------------------------------------------------------------
    def health_check(self):
        """Check all idle connections, repairing or removing broken ones."""
        with self._lock:
            keep = []
            for con in self._idle_cache:
                usable = self._is_usable(con)
                if not usable:
                    try:
                        con._ping_check(self._ping, reconnect=True)
                    except Exception:
                        usable = False
                    else:
                        usable = self._is_usable(con)
                if usable:
                    keep.append(con)
                else:
                    con._in_pool = False
                    self._discard_connection(con)
            self._idle_cache[:] = keep
            self._last_health_check = time.time()
            self._health_checks += 1
            self._lock.notify_all()
        return self.health_report()

    def auto_cleanup_invalid(self):
        """Remove idle connections that are no longer valid."""
        removed = 0
        with self._lock:
            keep = []
            for con in self._idle_cache:
                if self._is_usable(con):
                    keep.append(con)
                else:
                    con._in_pool = False
                    self._discard_connection(con)
                    removed += 1
            self._idle_cache[:] = keep
            self._last_cleanup_removed = removed
            self._lock.notify_all()
        return removed

    def health_report(self):
        """Return a dictionary describing the current pool health."""
        with self._lock:
            valid = 0
            for con in self._idle_cache:
                if self._is_usable(con):
                    valid += 1
            idle = len(self._idle_cache)
            return {
                "valid_connections": valid,
                "invalid_connections": idle - valid,
                "idle_connections": idle,
                "shared_connections": len(self._shared_cache),
                "total_connections": self._connections,
                "health_check_interval": self._health_check_interval,
                "last_health_check": self._last_health_check,
                "health_checks": self._health_checks,
            }

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))
