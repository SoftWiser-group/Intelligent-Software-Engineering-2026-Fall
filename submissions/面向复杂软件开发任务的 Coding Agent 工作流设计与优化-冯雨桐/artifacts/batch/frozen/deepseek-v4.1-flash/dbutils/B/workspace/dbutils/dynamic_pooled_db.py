"""DynamicPooledDB - a connection pool that can resize itself.

The pool builds on :class:`dbutils.pooled_db.PooledDB` and adds helpers for
dynamically growing and shrinking the idle cache and for changing the pool
configuration at runtime.
"""

from .pooled_db import PooledDB

__all__ = ["DynamicPooledDB"]


class DynamicPooledDB(PooledDB):
    """A connection pool whose cache limits can be adjusted at runtime."""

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
        *args,
        **kwargs
    ):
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
        self._maxcached_before_expand = self._maxcached
        self._dynamic_expansion_count = 0
        self._dynamic_shrink_count = 0

    # ------------------------------------------------------------------
    # internal helpers
    # ------------------------------------------------------------------
    def _trim_idle_cache(self, limit):
        """Discard idle connections until at most *limit* remain."""
        if limit is None or limit < 0:
            return 0
        removed = 0
        with self._lock:
            while len(self._idle_cache) > limit:
                con = self._idle_cache.pop(0)
                con._in_pool = False
                self._discard_connection(con)
                removed += 1
            self._lock.notify_all()
        return removed

    def _prefill_idle_cache(self):
        """Open connections until the minimum cache size is reached."""
        with self._lock:
            while len(self._idle_cache) < self._mincached:
                if (
                    self._maxconnections
                    and self._connections >= self._maxconnections
                ):
                    break
                con = self._create_connection()
                con._in_pool = True
                self._idle_cache.append(con)
            self._lock.notify_all()

    # ------------------------------------------------------------------
    # public dynamic scaling interface
    # ------------------------------------------------------------------
    def dynamic_expand(self):
        """Grow the maximum size of the idle cache."""
        with self._lock:
            self._maxcached_before_expand = self._maxcached
            increment = max(1, self._maxcached // 2)
            self._maxcached += increment
            if self._maxconnections:
                self._maxconnections = max(
                    self._maxconnections, self._maxcached
                )
            self._dynamic_expansion_count += 1
            return self._maxcached

    def dynamic_shrink(self):
        """Shrink the maximum size of the idle cache."""
        with self._lock:
            base = getattr(
                self, "_maxcached_before_expand", self._maxcached
            )
            target = base - 1
            if target >= self._maxcached:
                target = self._maxcached - 1
            self._maxcached = max(0, target)
            self._dynamic_shrink_count += 1
            maxcached = self._maxcached
            if self._mincached > self._maxcached:
                self._mincached = self._maxcached
        self._trim_idle_cache(maxcached)
        return maxcached

    def auto_cleanup(self):
        """Remove broken and surplus idle connections.

        The cache is trimmed so that it is always smaller than its maximum
        size (unless the maximum size is unlimited).
        """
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

            if self._maxcached:
                target = max(
                    0, min(self._mincached, self._maxcached - 1)
                )
            else:
                target = len(self._idle_cache)
            while len(self._idle_cache) > target:
                con = self._idle_cache.pop(0)
                con._in_pool = False
                self._discard_connection(con)
                removed += 1
            self._lock.notify_all()
        return removed

    def dynamic_adjust_config(
        self,
        mincached=None,
        maxcached=None,
        maxconnections=None,
        blocking=None,
        maxshared=None,
        maxusage=None,
        **kwargs
    ):
        """Change pool configuration values at runtime."""
        with self._lock:
            if mincached is not None:
                self._mincached = max(int(mincached), 0)
            if maxcached is not None:
                self._maxcached = max(int(maxcached), 0)
            if maxconnections is not None:
                self._maxconnections = max(int(maxconnections), 0)
            if blocking is not None:
                self._blocking = bool(blocking)
            if maxshared is not None:
                self._maxshared = max(int(maxshared), 0)
            if maxusage is not None:
                self._maxusage = (
                    maxusage if maxusage and maxusage > 0 else 0
                )
            if (
                self._maxconnections
                and self._mincached > self._maxconnections
            ):
                self._maxconnections = self._mincached
            if self._maxcached and len(self._idle_cache) > self._maxcached:
                while len(self._idle_cache) > self._maxcached:
                    con = self._idle_cache.pop(0)
                    con._in_pool = False
                    self._discard_connection(con)
            self._lock.notify_all()
        self._prefill_idle_cache()
        return self

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))
