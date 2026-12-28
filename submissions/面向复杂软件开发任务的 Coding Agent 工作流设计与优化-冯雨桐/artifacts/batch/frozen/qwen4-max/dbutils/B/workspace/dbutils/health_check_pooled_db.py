"""HealthCheckPooledDB - a DB-API 2 connection pool with health checks.

Extends PooledDB with periodic health checks of the pooled connections,
automatic cleanup of invalid connections and health status reports.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

import time

from .pooled_db import PooledDB

__all__ = ['HealthCheckPooledDB']


class HealthCheckPooledDB(PooledDB):
    """A connection pool that monitors the health of its connections.

    Accepts the same parameters as PooledDB plus health_check_interval
    (the number of seconds between automatic health checks).
    """

    version = '3.1.0'

    def __init__(
            self, creator, mincached=0, maxcached=0, maxshared=0,
            maxconnections=0, blocking=False, maxusage=0, setsession=None,
            reset=True, failures=None, ping=1, health_check_interval=60,
            *args, **kwargs):
        """Set up the pool with health monitoring."""
        super().__init__(
            creator, mincached, maxcached, maxshared, maxconnections,
            blocking, maxusage, setsession, reset, failures, ping,
            *args, **kwargs)
        self._health_check_interval = health_check_interval
        self._last_health_check = time.time()

    def connection(self, shareable=True):
        """Get a connection, running a health check when due."""
        if (self._health_check_interval
                and time.time() - self._last_health_check
                >= self._health_check_interval):
            self.health_check()
        return super().connection(shareable)

    def health_check(self):
        """Check the health of all idle and shared connections.

        Invalid connections are transparently reopened so that the
        pool keeps offering valid connections.
        """
        with self._condition:
            self._last_health_check = time.time()
            connections = list(self._idle_cache)
            connections.extend(
                shared._con for shared in self._shared_cache)
            for con in connections:
                try:
                    con._ping_check(7, reopen=True)
                except Exception:
                    try:
                        con._reset(force=True)
                        con._create()
                    except Exception:
                        pass
            return self.health_report()

    def auto_cleanup_invalid(self):
        """Remove invalid connections from the idle cache.

        Invalid connections are closed and discarded; the pool is
        refilled up to the configured minimum number of connections.
        """
        with self._condition:
            for con in list(self._idle_cache):
                if not con.valid:
                    self._idle_cache.remove(con)
                    try:
                        con._close()
                    except Exception:
                        pass
            while len(self._idle_cache) < self._mincached:
                self._idle_cache.append(self.steady_connection())
            return len(self._idle_cache)

    def health_report(self):
        """Generate a health status report for the pool."""
        with self._condition:
            connections = list(self._idle_cache)
            connections.extend(
                shared._con for shared in self._shared_cache)
            valid = sum(1 for con in connections if con.valid)
            return {
                'valid_connections': valid,
                'invalid_connections': len(connections) - valid,
                'idle_connections': len(self._idle_cache),
                'shared_connections': len(self._shared_cache),
                'active_connections': self._connections,
                'last_health_check': self._last_health_check,
                'health_check_interval': self._health_check_interval,
            }
