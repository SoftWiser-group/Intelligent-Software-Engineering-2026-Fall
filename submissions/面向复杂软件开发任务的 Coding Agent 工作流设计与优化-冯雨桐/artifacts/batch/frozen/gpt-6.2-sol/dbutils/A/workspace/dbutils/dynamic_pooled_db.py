"""A DB-API pool with a resizable idle cache."""

from time import monotonic

from .pooled_db import PooledDB


class DynamicPooledDB(PooledDB):
    """Adapt the idle cache to peak demand and allow explicit reconfiguration."""

    def __init__(self, *args, idle_timeout=60, **kwargs):
        if idle_timeout is not None and idle_timeout < 0:
            raise ValueError('idle_timeout must be nonnegative')
        self._idle_timeout = idle_timeout
        super().__init__(*args, **kwargs)
        self._idle_since = monotonic()

    def _get_available(self, shareable):
        if (self._idle_timeout and not self._connections
                and monotonic() - self._idle_since >= self._idle_timeout):
            self.auto_cleanup()
            if self._maxcached > max(1, self._mincached):
                self.dynamic_shrink()
            self._idle_since = monotonic()
        lease = super()._get_available(shareable)
        if lease is not None and self._maxcached and self._connections > self._maxcached:
            self.dynamic_expand()
        return lease

    def cache(self, con, generation=None):
        with self._lock:
            super().cache(con, generation)
            if not self._connections:
                self._idle_since = monotonic()

    def dynamic_expand(self):
        """Increase a finite idle limit by half, within the total connection cap."""
        with self._lock:
            if self._maxcached:
                target = self._maxcached + max(1, self._maxcached // 2)
                if self._maxconnections:
                    target = min(target, self._maxconnections)
                self._maxcached = max(self._maxcached, target)
            return self._maxcached

    def _trim(self, target):
        with self._lock:
            excess = self._idle_cache[target:]
            del self._idle_cache[target:]
            for con in excess:
                con._close()
            return len(excess)

    def dynamic_shrink(self):
        """Halve the idle limit down to the configured minimum and trim excess."""
        with self._lock:
            current = self._maxcached or max(2, len(self._idle_cache))
            self._maxcached = max(1, self._mincached, current // 2)
            self._trim(self._maxcached)
            return self._maxcached

    def auto_cleanup(self):
        """Close surplus idle connections while keeping the warm minimum."""
        with self._lock:
            return self._trim(self._mincached)

    def dynamic_adjust_config(self, mincached=None, maxcached=None):
        """Set either idle cache limit and resize the warm cache immediately."""
        with self._lock:
            minimum = self._mincached if mincached is None else max(0, mincached)
            maximum = self._maxcached if maxcached is None else max(0, maxcached)
            if self._maxconnections:
                minimum = min(minimum, self._maxconnections)
            self._mincached = minimum
            self._maxcached = max(minimum, maximum) if maximum else 0
            if self._maxcached:
                self._trim(self._maxcached)
            self._warm_cache()
            self._lock.notify_all()
