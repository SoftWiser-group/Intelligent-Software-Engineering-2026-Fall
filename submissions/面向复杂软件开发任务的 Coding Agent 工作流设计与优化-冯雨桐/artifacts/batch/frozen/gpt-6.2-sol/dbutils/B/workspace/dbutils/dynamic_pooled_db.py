"""A steady pool with live resizing of its idle cache and capacity."""

from operator import index

from .pooled_db import PooledDB


def _limit(value):
    value = index(value)
    if value < 0:
        raise ValueError('Pool limits must be non-negative')
    return value


class DynamicPooledDB(PooledDB):
    """Adapt retained idle capacity to physical checkout demand within the pool limits."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._quiet_returns = 0
        self._set_idle_target(self._mincached)

    def _set_idle_target(self, target):
        target = max(1, self._mincached, target)
        if self._maxcached:
            target = min(target, self._maxcached)
        if self._maxconnections:
            target = min(target, self._maxconnections)
        self._idle_target = target

    def _try_connection(self, shareable):
        lease = super()._try_connection(shareable)
        if lease is not None:
            if self._connections > self._idle_target:
                self._set_idle_target(self._connections)
            if self._connections * 2 > self._idle_target:
                self._quiet_returns = 0
        return lease

    def _can_cache(self, generation):
        return len(self._idle_cache) < self._idle_target and super()._can_cache(generation)

    def _return_connection(self, con, generation):
        super()._return_connection(con, generation)
        if generation is not None and generation != self._generation:
            return
        if self._connections * 2 > self._idle_target:
            self._quiet_returns = 0
            return
        self._quiet_returns += 1
        if self._quiet_returns >= 3:
            self._quiet_returns = 0
            self._set_idle_target((self._idle_target + 1) // 2)
            self._trim_idle(self._idle_target)

    def dynamic_expand(self):
        """Grow a bounded idle cache by half, up to the physical limit."""
        with self._lock:
            if self._maxcached:
                target = self._maxcached + max(1, self._maxcached // 2)
                self.dynamic_adjust_config(maxcached=target)
            return self._maxcached

    def dynamic_shrink(self):
        """Halve idle capacity, preserving the floor and all active leases."""
        with self._lock:
            size = self._maxcached or len(self._idle_cache)
            self.dynamic_adjust_config(maxcached=max(1, size // 2))
            return self._maxcached

    def _trim_idle(self, target):
        removed = 0
        while len(self._idle_cache) > target:
            self._idle_cache.pop(0)._close()
            removed += 1
        return removed

    def auto_cleanup(self):
        """Close idle connections beyond the configured minimum."""
        with self._lock:
            self._quiet_returns = 0
            self._set_idle_target(self._mincached)
            return self._trim_idle(self._mincached)

    def dynamic_adjust_config(self, mincached=None, maxcached=None, maxconnections=None):
        """Change limits and prewarm idle connections up to available capacity."""
        with self._lock:
            minimum = self._mincached if mincached is None else _limit(mincached)
            maximum = self._maxcached if maxcached is None else _limit(maxcached)
            total = self._maxconnections if maxconnections is None else _limit(maxconnections)
            if total:
                minimum = min(minimum, total)
                if maximum:
                    maximum = min(maximum, total)
            if maximum:
                maximum = max(minimum, maximum)
            self._mincached = minimum
            self._maxcached = maximum
            self._maxconnections = total
            self._quiet_returns = 0
            self._set_idle_target(max(self._connections, self._idle_target))

            space = max(0, total - self._connections) if total else None
            if space is not None:
                self._trim_idle(space)
            if maximum:
                self._trim_idle(maximum)
            warm = minimum if space is None else min(space, minimum)
            try:
                while len(self._idle_cache) < warm:
                    self._idle_cache.append(self._open_connection())
            finally:
                self._lock.notify_all()
