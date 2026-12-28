"""DynamicPooledDB - a DB-API 2 connection pool with dynamic scaling.

Extends PooledDB with the ability to dynamically expand and shrink
the pool, automatically clean up idle connections and adjust the
pool configuration at runtime.

Usage::

    from dbutils.dynamic_pooled_db import DynamicPooledDB
    pool = DynamicPooledDB(pgdb, mincached=5, maxcached=20,
                           maxconnections=50, blocking=True)
    pool.dynamic_expand()   # grow the pool under high load
    pool.dynamic_shrink()   # shrink the pool under low load
    pool.auto_cleanup()     # clean up surplus idle connections

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

from .pooled_db import PooledDB

__all__ = ['DynamicPooledDB']


class DynamicPooledDB(PooledDB):
    """A DB-API 2 connection pool that can scale dynamically.

    All parameters of PooledDB are supported; in addition the pool
    size limits can be changed at runtime with the dynamic_* methods.
    """

    version = 'DBUtils 3.1.0'

    def dynamic_expand(self, factor=None):
        """Dynamically expand the pool.

        Increase the maximum number of idle connections (by 50 percent
        by default, or by the given factor) so that more connections
        can be kept warm under high load.
        """
        with self._lock:
            current = self._maxcached or self._mincached or 1
            if factor is None:
                new = current + max(1, current // 2)
            else:
                new = max(1, int(current * factor))
                if new <= current:
                    new = current + 1
            self._maxcached = new
            if self._maxconnections and self._maxconnections < new:
                self._maxconnections = new
            self._lock.notify_all()
        return self._maxcached

    def dynamic_shrink(self, factor=0.5):
        """Dynamically shrink the pool.

        Halve the maximum number of idle connections (or apply the
        given factor) and close surplus idle connections.
        """
        with self._lock:
            current = self._maxcached or self._mincached or 1
            new = max(1, int(current * factor))
            if new >= current:
                new = max(1, current - 1)
            self._maxcached = new
            self._trim_idle_cache()
            self._lock.notify_all()
        return self._maxcached

    def _trim_idle_cache(self):
        """Close idle connections exceeding the maximum cache size."""
        while self._maxcached and len(self._idle_cache) > self._maxcached:
            con = self._idle_cache.pop()
            con._close()

    def auto_cleanup(self):
        """Automatically clean up idle connections.

        Closes idle connections that exceed the minimum number of
        cached connections, keeping only the warm core of the pool.
        """
        with self._lock:
            keep = max(self._mincached, 0)
            while len(self._idle_cache) > keep:
                con = self._idle_cache.pop()
                con._close()
            self._lock.notify_all()
        return len(self._idle_cache)

    def dynamic_adjust_config(
        self, mincached=None, maxcached=None, maxconnections=None
    ):
        """Dynamically adjust the pool configuration.

        Any parameter that is None is left unchanged.
        """
        with self._lock:
            if mincached is not None:
                self._mincached = mincached
            if maxcached is not None:
                self._maxcached = maxcached
            if maxconnections is not None:
                self._maxconnections = maxconnections
            if self._maxcached and self._maxcached < self._mincached:
                self._maxcached = self._mincached
            # warm up the pool to the new minimum size
            while len(self._idle_cache) < self._mincached and (
                not self._maxconnections
                or len(self._idle_cache) + self._connections
                < self._maxconnections
            ):
                self._idle_cache.append(self.steady_connection())
                self._connections += 1
            self._trim_idle_cache()
            self._lock.notify_all()
