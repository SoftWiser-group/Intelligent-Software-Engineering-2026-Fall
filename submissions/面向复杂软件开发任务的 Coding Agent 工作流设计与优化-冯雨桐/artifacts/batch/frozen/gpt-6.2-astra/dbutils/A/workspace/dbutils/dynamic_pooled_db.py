"""Adjustable idle-cache budget with growth under checkout pressure."""
from ._common import limit
from .pooled_db import PooledDB


class DynamicPooledDB(PooledDB):
    def __init__(self, creator, *args, **kwargs):
        super().__init__(creator, *args, **kwargs)
        self._idle_budget = self._maxcached

    def cache(self, con):
        with self._lock:
            super().cache(con)
            if not self._connections and self._idle_budget and self._maxcached > self._idle_budget:
                self._maxcached = self._idle_budget
                self._trim(self._maxcached)

    def dynamic_expand(self):
        with self._lock:
            current = self._maxcached
            if current:
                target = current + max(1, current // 4)
                self._maxcached = min(target, self._maxconnections or target)
            return self._maxcached

    def dynamic_shrink(self):
        with self._lock:
            current = self._maxcached or (len(self._idle_cache) + self._connections)
            self._maxcached = max(self._mincached, 1, current * 2 // 3)
            self._trim(self._maxcached)
            return self._maxcached

    def _trim(self, count):
        while len(self._idle_cache) > count:
            self._idle_cache.pop().close()

    def auto_cleanup(self):
        with self._lock:
            self._trim(self._mincached)

    def _try_acquire(self, shareable):
        lease = super()._try_acquire(shareable)
        if lease and self._maxcached and self._connections > self._maxcached:
            self.dynamic_expand()
        return lease

    def dynamic_adjust_config(self, mincached=None, maxcached=None):
        with self._lock:
            low = self._mincached if mincached is None else limit(mincached, 'mincached')
            high = self._maxcached if maxcached is None else limit(maxcached, 'maxcached')
            if high and low > high:
                raise ValueError('mincached exceeds maxcached')
            if self._maxconnections and max(low, high) > self._maxconnections:
                raise ValueError('cache size exceeds maxconnections')
            self._mincached, self._maxcached = low, high
            self._idle_budget = high
            if high:
                self._trim(high)
            if not self._closed:
                target = low
                if self._maxconnections:
                    target = min(low, self._maxconnections - self._connections)
                while len(self._idle_cache) < target:
                    self._idle_cache.append(self.steady_connection())
