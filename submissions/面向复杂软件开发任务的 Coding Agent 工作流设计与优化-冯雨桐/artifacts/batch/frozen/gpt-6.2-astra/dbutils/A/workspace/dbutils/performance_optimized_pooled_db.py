"""Pool with checkout and physical-return latency measurements."""
from time import perf_counter

from .pooled_db import InvalidConnectionError, PooledDB


class PerformanceOptimizedPooledDB(PooledDB):
    def __init__(self, creator, *args, performance_optimization=True, **kwargs):
        super().__init__(creator, *args, **kwargs)
        self._acquired = self._released = 0
        self._acquire_seconds = self._release_seconds = 0.0
        self._release_timeout = None
        self._concurrency_optimized = self._acquisition_optimized = False
        self._cache_strategy_optimized = False
        if performance_optimization:
            self.optimize_connection_acquisition()
            self.optimize_cache_strategy()
            self.optimize_concurrency()

    def connection(self, shareable=True):
        start = perf_counter()
        lease = super().connection(shareable)
        with self._lock:
            self._acquired += 1
            self._acquire_seconds += perf_counter() - start
        return lease

    def cache(self, con):
        start = perf_counter()
        with self._lock:
            super().cache(con)
            elapsed = perf_counter() - start
            self._released += 1
            self._release_seconds += elapsed
            if (self._release_timeout is not None and elapsed > self._release_timeout
                    and self._idle_cache and self._idle_cache[-1] is con):
                self._idle_cache.pop().close()

    def performance_report(self):
        with self._lock:
            return {'connection_acquisition_time': self._acquire_seconds / max(1, self._acquired),
                    'connection_release_time': self._release_seconds / max(1, self._released),
                    'acquisitions': self._acquired, 'physical_returns': self._released}

    def optimize_connection_acquisition(self):
        with self._lock:
            if self._closed:
                raise InvalidConnectionError('Pool has been closed')
            if not self._idle_cache and self._free_slot():
                self._idle_cache.append(self.steady_connection())
            self._acquisition_optimized = True

    def optimize_cache_strategy(self):
        with self._lock:
            self._cache_strategy_optimized = self._lifo = True

    def optimize_concurrency(self):
        with self._lock:
            self._concurrency_optimized = True

    def _notify_return(self):
        if self._concurrency_optimized and not self._maxshared:
            self._lock.notify()
        else:
            super()._notify_return()

    def set_performance_tuning_config(self, acquisition_timeout=None, release_timeout=None):
        if any(t is not None and t < 0 for t in (acquisition_timeout, release_timeout)):
            raise ValueError('Timeouts must be non-negative')
        with self._lock:
            self._acquisition_timeout = acquisition_timeout
            self._release_timeout = release_timeout
