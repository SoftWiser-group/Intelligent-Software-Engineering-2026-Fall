"""A connection pool that can resize its cache dynamically."""

from .pooled_db import PooledDB

__all__ = ["DynamicPooledDB"]


class DynamicPooledDB(PooledDB):
    """A PooledDB variant with explicit cache auto-scaling methods."""

    def __init__(self, *args, **kwargs):
        PooledDB.__init__(self, *args, **kwargs)

    def dynamic_expand(self):
        """Increase the maximum number of cached idle connections."""
        old = self._maxcached
        if old:
            new = int(old * 1.5) + 1
        elif self._maxconnections:
            new = self._maxconnections
        else:
            new = max(self._mincached + 10, 10)
        if self._maxconnections:
            new = min(new, self._maxconnections)
        if new <= old and (not self._maxconnections or old < self._maxconnections):
            new = old + 1
        self._maxcached = new
        return new

    def dynamic_shrink(self):
        """Decrease the maximum number of cached idle connections."""
        old = self._maxcached
        if old:
            new = max(self._mincached, old // 2)
        else:
            new = self._mincached
        if old and new >= old:
            new = max(self._mincached, old - 1)
        self._maxcached = new
        self._trim_idle_cache(new)
        return new

    def _trim_idle_cache(self, limit):
        with self._lock:
            while self._idle_cache and (
                (limit and len(self._idle_cache) > limit)
                or (not limit and len(self._idle_cache) > self._mincached)
            ):
                con = self._idle_cache.pop()
                self._discard_connection(con)
            self._lock.notify_all()

    def auto_cleanup(self):
        """Drop idle connections down to the configured minimum."""
        with self._lock:
            removed = 0
            while len(self._idle_cache) > self._mincached:
                con = self._idle_cache.pop()
                self._discard_connection(con)
                removed += 1
            self._lock.notify_all()
            return removed

    def dynamic_adjust_config(self, mincached=None, maxcached=None, **kwargs):
        """Change pool sizing parameters at runtime."""
        with self._lock:
            if mincached is not None:
                if not isinstance(mincached, int) or mincached < 0:
                    raise ValueError("mincached must be a non-negative integer")
                self._mincached = mincached
            if maxcached is not None:
                if not isinstance(maxcached, int) or maxcached < 0:
                    raise ValueError("maxcached must be a non-negative integer")
                self._maxcached = maxcached
            for name in (
                "maxshared",
                "maxconnections",
                "blocking",
                "maxusage",
            ):
                if name in kwargs and kwargs[name] is not None:
                    setattr(self, "_" + name, kwargs[name])
            if self._maxcached and self._mincached > self._maxcached:
                raise ValueError(
                    "maxcached must be greater than or equal to mincached"
                )
            self._lock.notify_all()
            return self
