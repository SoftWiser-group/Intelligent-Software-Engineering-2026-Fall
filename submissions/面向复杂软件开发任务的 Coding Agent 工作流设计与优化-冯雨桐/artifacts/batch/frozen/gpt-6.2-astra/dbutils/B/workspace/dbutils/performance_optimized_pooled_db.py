"""Pool instrumentation and optional cache and wake-up tuning."""

from math import isfinite
from time import monotonic

from .pooled_db import PooledDB


class PerformanceOptimizedPooledDB(PooledDB):
    def __init__(self, *args, performance_optimization=True, **kwargs):
        self._acquisition_time = self._release_time = 0.0
        self._acquisition_count = self._release_count = 0
        self._slow_releases = 0
        self._release_timeout = self._acquisition_timeout = None
        self._acquisition_optimized = self._cache_strategy_optimized = False
        self._concurrency_optimized = False
        super().__init__(*args, **kwargs)
        if performance_optimization:
            self.optimize_connection_acquisition()
            self.optimize_cache_strategy()
            self.optimize_concurrency()

    def connection(self, shareable=True):
        start = monotonic()
        with self._lock:
            timeout = self._acquisition_timeout
            lease = self._acquire(shareable, None if timeout is None else start + timeout)
            self._acquisition_count += 1
            self._acquisition_time += monotonic() - start
            return lease

    def _return_lease(self, lease):
        start = monotonic()
        with self._lock:
            if super()._return_lease(lease):
                duration = monotonic() - start
                self._release_count += 1
                self._release_time += duration
                if self._release_timeout is not None and duration > self._release_timeout:
                    self._slow_releases += 1

    def performance_report(self):
        """Return cumulative successful checkout and return times in seconds."""
        with self._lock:
            return {'connection_acquisition_time': self._acquisition_time,
                    'connection_release_time': self._release_time,
                    'acquisitions': self._acquisition_count,
                    'releases': self._release_count,
                    'slow_releases': self._slow_releases}

    def optimize_connection_acquisition(self):
        with self._lock:
            if not self._closed and not self._idle_cache and not self._connections:
                self._idle_cache.append(self.steady_connection())
            self._acquisition_optimized = True

    def optimize_cache_strategy(self):
        with self._lock:
            self._idle_index = -1  # Reuse the hottest connection with an O(1) pop.
            self._cache_strategy_optimized = True

    def optimize_concurrency(self):
        with self._lock:
            self._concurrency_optimized = True

    def _wake_borrowers(self):
        if self._concurrency_optimized and not self._maxshared:
            self._lock.notify()
        else:
            super()._wake_borrowers()

    def set_performance_tuning_config(self, acquisition_timeout=None, release_timeout=None):
        """Set a capacity wait limit and a reporting threshold for slow returns."""
        for value in (acquisition_timeout, release_timeout):
            if value is not None and (value < 0 or not isfinite(value)):
                raise ValueError('Timeout must be finite and nonnegative')
        with self._lock:
            self._acquisition_timeout = acquisition_timeout
            self._release_timeout = release_timeout
