"""HealthCheckPooledDB - a DB-API 2 connection pool with health checks.

Extends PooledDB with periodic health checks of the pooled
connections, automatic cleanup of invalid connections and health
status reports.

Usage::

    from dbutils.health_check_pooled_db import HealthCheckPooledDB
    pool = HealthCheckPooledDB(pgdb, mincached=5, maxcached=20,
                               health_check_interval=60)
    pool.health_check()          # check and revive idle connections
    pool.auto_cleanup_invalid()  # remove dead connections
    report = pool.health_report()

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

import time

from .pooled_db import PooledDB

__all__ = ['HealthCheckPooledDB']


class HealthCheckPooledDB(PooledDB):
    """A DB-API 2 connection pool with connection health monitoring.

    All parameters of PooledDB are supported, plus:

    health_check_interval: number of seconds between automatic health
        checks that are carried out whenever connections are requested
        (0 or None means checks are only run manually)
    """

    version = 'DBUtils 3.1.0'

    def __init__(self, *args, health_check_interval=60, **kwargs):
        """Set up the health checking connection pool."""
        super().__init__(*args, **kwargs)
        self._health_check_interval = health_check_interval or 0
        self._last_health_check = time.monotonic()
        self._health_check_count = 0
        self._revived_connections = 0
        self._removed_connections = 0

    @staticmethod
    def _is_valid(con):
        """Check whether an idle steady connection is still alive."""
        underlying = con.__dict__.get('_con')
        if underlying is None:
            return False
        try:
            alive = underlying.ping()
        except (AttributeError, IndexError, TypeError, ValueError):
            alive = getattr(underlying, 'valid', True)
        except Exception:  # noqa: BLE001
            alive = False
        return True if alive is None else bool(alive)

    def health_check(self):
        """Check the health of all idle connections.

        Invalid connections are transparently reopened so that the
        idle cache contains only valid connections afterwards.
        Returns the number of connections that had to be revived.
        """
        revived = 0
        with self._lock:
            for con in self._idle_cache:
                if not self._is_valid(con):
                    con._reopen()
                    revived += 1
            self._last_health_check = time.monotonic()
            self._health_check_count += 1
            self._revived_connections += revived
        return revived

    def auto_cleanup_invalid(self):
        """Remove invalid connections from the idle cache.

        Returns the number of removed connections.
        """
        removed = 0
        with self._lock:
            healthy = []
            for con in self._idle_cache:
                if self._is_valid(con):
                    healthy.append(con)
                else:
                    con._close()
                    removed += 1
            self._idle_cache = healthy
            # keep the warm core of the pool at the minimum size
            while len(self._idle_cache) < self._mincached and (
                not self._maxconnections
                or len(self._idle_cache) + self._connections
                < self._maxconnections
            ):
                self._idle_cache.append(self.steady_connection())
                self._connections += 1
            self._removed_connections += removed
            self._lock.notify_all()
        return removed

    def health_report(self):
        """Generate a health status report for the pool."""
        with self._lock:
            valid = sum(1 for con in self._idle_cache if self._is_valid(con))
            invalid = len(self._idle_cache) - valid
            return {
                'valid_connections': valid,
                'invalid_connections': invalid,
                'idle_connections': len(self._idle_cache),
                'shared_connections': len(self._shared_cache),
                'total_connections': len(self._idle_cache) + self._connections,
                'mincached': self._mincached,
                'maxcached': self._maxcached,
                'maxconnections': self._maxconnections,
                'health_check_interval': self._health_check_interval,
                'health_check_count': self._health_check_count,
                'revived_connections': self._revived_connections,
                'removed_connections': self._removed_connections,
                'last_health_check': self._last_health_check,
            }

    def connection(self, shareable=True):
        """Get a connection, running a health check when due."""
        interval = self._health_check_interval
        if interval and time.monotonic() - self._last_health_check >= interval:
            self.health_check()
        return super().connection(shareable)
