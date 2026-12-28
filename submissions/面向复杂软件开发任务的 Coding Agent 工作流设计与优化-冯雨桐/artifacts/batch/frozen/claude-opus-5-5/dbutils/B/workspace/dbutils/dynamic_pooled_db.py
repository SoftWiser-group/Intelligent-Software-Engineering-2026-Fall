"""DynamicPooledDB - a PooledDB whose cache limits can change at runtime.

Usage::

    from dbutils.dynamic_pooled_db import DynamicPooledDB

    pool = DynamicPooledDB(pgdb, mincached=5, maxcached=20)
    pool.dynamic_expand()   # maxcached grows by the expansion step
    pool.dynamic_shrink()   # maxcached shrinks below the configured value
    pool.auto_cleanup()     # close idle connections above the limits

Expanding and shrinking are both computed from the configured base
value of maxcached, so expand() followed by shrink() yields a value
below the original configuration instead of returning to it.
"""

from .pooled_db import PooledDB

__all__ = ['DynamicPooledDB']


class DynamicPooledDB(PooledDB):
    """Connection pool with adjustable idle cache limits."""

    def __init__(self, creator, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=None,
                 setsession=None, reset=True, failures=None, ping=1,
                 *args, step=None, **kwargs):
        """Set up the pool; step is the amount to expand or shrink by.

        By default, step is a quarter of maxcached (at least 1).
        All other parameters are the same as for PooledDB.
        """
        super().__init__(
            creator, mincached, maxcached, maxshared, maxconnections,
            blocking, maxusage, setsession, reset, failures, ping,
            *args, **kwargs)
        self._base_maxcached = self._maxcached
        self._step = step or max(1, self._maxcached // 4)

    def dynamic_expand(self):
        """Raise maxcached above its configured value by one step.

        The new value never exceeds maxconnections (if set).
        """
        with self._lock:
            new = self._base_maxcached + self._step
            if self._maxconnections:
                new = min(new, self._maxconnections)
            self._maxcached = max(new, self._mincached)
            self._lock.notify_all()
        return self._maxcached

    def dynamic_shrink(self):
        """Lower maxcached below its configured value by one step.

        The new value never goes below mincached (or 1), and surplus idle
        connections are closed.
        """
        with self._lock:
            base = self._base_maxcached or len(self._idle_cache) + self._step
            self._maxcached = max(
                base - self._step, self._mincached, 1)
        self.auto_cleanup()
        return self._maxcached

    def auto_cleanup(self):
        """Close idle connections so the idle cache is below maxcached.

        At least mincached connections are kept. Returns the number of
        closed connections.
        """
        closed = 0
        with self._lock:
            if self._maxcached:
                keep = max(self._maxcached - 1, self._mincached)
                while len(self._idle_cache) > keep:
                    con = self._idle_cache.pop()
                    try:
                        con.close()
                    except Exception:  # noqa: S110
                        pass
                    closed += 1
        return closed

    def dynamic_adjust_config(self, mincached=None, maxcached=None):
        """Set new values for mincached and/or maxcached.

        maxcached is raised to mincached if necessary, the new value becomes
        the base for subsequent expand/shrink calls, and the idle cache is
        filled up to mincached.
        """
        with self._lock:
            if mincached is not None:
                if mincached < 0:
                    raise ValueError("'mincached' must not be negative.")
                self._mincached = mincached
            if maxcached is not None:
                if maxcached < 0:
                    raise ValueError("'maxcached' must not be negative.")
                self._maxcached = maxcached
            if self._maxcached and self._maxcached < self._mincached:
                self._maxcached = self._mincached
            self._base_maxcached = self._maxcached
            missing = self._mincached - len(self._idle_cache)
        idle = [self.dedicated_connection() for _ in range(max(missing, 0))]
        while idle:
            idle.pop().close()
