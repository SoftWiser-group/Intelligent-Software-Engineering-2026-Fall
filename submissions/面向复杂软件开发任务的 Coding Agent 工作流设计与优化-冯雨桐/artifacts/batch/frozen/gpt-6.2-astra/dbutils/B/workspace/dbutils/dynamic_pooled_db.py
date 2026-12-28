"""Adjust the idle cache footprint while preserving outstanding leases."""

from .pooled_db import InvalidConnectionError, PooledDB


class DynamicPooledDB(PooledDB):
    def dynamic_adjust_config(self, mincached=None, maxcached=None):
        """Apply cache bounds and prewarm up to the available physical capacity."""
        with self._lock:
            if self._closed:
                raise InvalidConnectionError('Pool is closed')
            floor = self._mincached if mincached is None else mincached
            ceiling = self._maxcached if maxcached is None else maxcached
            if min(floor, ceiling) < 0 or (ceiling and floor > ceiling):
                raise ValueError('Inconsistent cache bounds')
            target = floor
            if self._maxconnections:
                target = min(target, self._maxconnections - self._connections)
            fresh = []
            try:
                for _ in range(target - len(self._idle_cache)):
                    fresh.append(self.steady_connection())
            except BaseException:
                for con in fresh:
                    con._close()
                raise
            self._idle_cache.extend(fresh)
            self._mincached, self._maxcached = floor, ceiling
            if ceiling:
                self._trim(ceiling)
            self._lock.notify_all()

    def _trim(self, target):
        while len(self._idle_cache) > target:
            self._idle_cache.pop()._close()

    def dynamic_expand(self):
        with self._lock:
            if self._maxcached:  # Zero already allows an unlimited idle cache.
                self.dynamic_adjust_config(maxcached=self._maxcached + max(1, self._maxcached // 4))

    def dynamic_shrink(self):
        with self._lock:
            size = self._maxcached or len(self._idle_cache)
            self.dynamic_adjust_config(maxcached=max(self._mincached, 1, size // 2))

    def auto_cleanup(self):
        """Shed idle capacity down to the warm cache floor."""
        with self._lock:
            self._trim(self._mincached)
