"""DynamicPooledDB - a DB-API 2 connection pool with dynamic scaling.

Extends PooledDB with the ability to dynamically expand and shrink the
pool, automatically clean up idle connections and adjust the pool
configuration at runtime.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from .pooled_db import PooledDB

__all__ = ['DynamicPooledDB']


class DynamicPooledDB(PooledDB):
    """A connection pool that can dynamically adjust its size.

    Accepts the same parameters as PooledDB and adds methods for
    dynamic expansion, shrinking, cleanup and reconfiguration.
    """

    version = '3.1.0'

    def dynamic_expand(self, factor=1.5, step=5):
        """Dynamically expand the pool.

        Increase the maximum number of cached idle connections
        (and the overall connection limit accordingly).
        """
        with self._condition:
            if self._maxcached:
                new_maxcached = max(
                    self._maxcached + 1,
                    int(self._maxcached * factor),
                    self._maxcached + step)
            else:
                new_maxcached = max(step, len(self._idle_cache) + step)
            self._maxcached = new_maxcached
            if self._maxconnections and self._maxconnections < new_maxcached:
                self._maxconnections = new_maxcached
            self._condition.notify_all()
            return self._maxcached

    def dynamic_shrink(self, factor=0.5, step=1):
        """Dynamically shrink the pool.

        Decrease the maximum number of cached idle connections,
        never going below the configured minimum, and trim the
        idle cache accordingly.
        """
        with self._condition:
            if self._maxcached:
                new_maxcached = min(
                    self._maxcached - step,
                    int(self._maxcached * factor))
                self._maxcached = max(self._mincached, new_maxcached, 1)
            self._trim_idle_cache()
            return self._maxcached

    def _trim_idle_cache(self):
        """Close idle connections exceeding the maximum cache size."""
        if self._maxcached:
            while len(self._idle_cache) > self._maxcached:
                con = self._idle_cache.pop()
                try:
                    con._close()
                except Exception:
                    pass

    def auto_cleanup(self):
        """Automatically clean up idle connections.

        Removes invalid connections and trims the idle cache to the
        configured maximum size.
        """
        with self._condition:
            for con in list(self._idle_cache):
                if not con.valid:
                    self._idle_cache.remove(con)
                    try:
                        con._close()
                    except Exception:
                        pass
            self._trim_idle_cache()
            return len(self._idle_cache)

    def dynamic_adjust_config(
            self, mincached=None, maxcached=None, maxshared=None,
            maxconnections=None, blocking=None):
        """Dynamically adjust the pool configuration.

        Updates the given bounds, keeps them consistent, fills the
        pool up to the new minimum and trims it to the new maximum.
        """
        with self._condition:
            if mincached is not None:
                self._mincached = mincached
            if maxcached is not None:
                self._maxcached = maxcached
            if maxshared is not None:
                self._maxshared = maxshared
            if maxconnections is not None:
                self._maxconnections = maxconnections
            if blocking is not None:
                self._blocking = blocking
            if self._maxcached and self._maxcached < self._mincached:
                self._maxcached = self._mincached
            if self._maxconnections:
                if self._maxconnections < self._maxcached:
                    self._maxconnections = self._maxcached
            while len(self._idle_cache) < self._mincached:
                self._idle_cache.append(self.steady_connection())
            self._trim_idle_cache()
            self._condition.notify_all()
