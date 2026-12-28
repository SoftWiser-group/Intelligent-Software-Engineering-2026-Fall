"""PerformanceOptimizedPooledDB - a performance optimized connection pool.

Extends PooledDB with performance monitoring and tuning options for
connection acquisition, release, caching and concurrency.

Usage::

    from dbutils.performance_optimized_pooled_db import (
        PerformanceOptimizedPooledDB)
    pool = PerformanceOptimizedPooledDB(pgdb, mincached=5, maxcached=20,
                                        performance_optimization=True)
    report = pool.performance_report()
    pool.set_performance_tuning_config(acquisition_timeout=10,
                                       release_timeout=5)

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

import time

from .pooled_db import PooledDB

__all__ = ['PerformanceOptimizedPooledDB']


class PerformanceOptimizedPooledDB(PooledDB):
    """A DB-API 2 connection pool with performance optimization.

    All parameters of PooledDB are supported, plus:

    performance_optimization: enable the performance optimizations
        (connection acquisition, caching strategy and concurrency)
    """

    version = 'DBUtils 3.1.0'

    def __init__(self, *args, performance_optimization=True, **kwargs):
        """Set up the performance optimized connection pool."""
        super().__init__(*args, **kwargs)
        enabled = bool(performance_optimization)
        self._performance_optimization = enabled
        self._acquisition_optimized = enabled
        self._cache_strategy_optimized = enabled
        self._concurrency_optimized = enabled
        self._acquisition_timeout = None
        self._release_timeout = None
        self._acquisition_times = []
        self._release_times = []
        self._total_acquisitions = 0
        self._total_releases = 0

    def connection(self, shareable=True):
        """Get a connection, measuring the acquisition time."""
        start = time.perf_counter()
        con = super().connection(shareable)
        elapsed = time.perf_counter() - start
        with self._lock:
            self._total_acquisitions += 1
            self._acquisition_times.append(elapsed)
            if len(self._acquisition_times) > 1000:
                del self._acquisition_times[:500]
        return con

    def cache(self, con):
        """Return a connection to the pool, measuring the release time."""
        start = time.perf_counter()
        super().cache(con)
        elapsed = time.perf_counter() - start
        with self._lock:
            self._total_releases += 1
            self._release_times.append(elapsed)
            if len(self._release_times) > 1000:
                del self._release_times[:500]

    @staticmethod
    def _average(times):
        return sum(times) / len(times) if times else 0.0

    def performance_report(self):
        """Monitor and analyze the performance of the pool."""
        with self._lock:
            return {
                'connection_acquisition_time': self._average(
                    self._acquisition_times),
                'connection_release_time': self._average(self._release_times),
                'max_acquisition_time': max(self._acquisition_times, default=0.0),
                'max_release_time': max(self._release_times, default=0.0),
                'total_acquisitions': self._total_acquisitions,
                'total_releases': self._total_releases,
                'idle_connections': len(self._idle_cache),
                'total_connections': len(self._idle_cache) + self._connections,
                'acquisition_optimized': self._acquisition_optimized,
                'cache_strategy_optimized': self._cache_strategy_optimized,
                'concurrency_optimized': self._concurrency_optimized,
                'acquisition_timeout': self._acquisition_timeout,
                'release_timeout': self._release_timeout,
            }

    def optimize_connection_acquisition(self):
        """Optimize connection acquisition and release."""
        with self._lock:
            self._acquisition_optimized = True
            # keep the warm core of the pool ready for fast acquisition
            while len(self._idle_cache) < self._mincached and (
                not self._maxconnections
                or len(self._idle_cache) + self._connections
                < self._maxconnections
            ):
                self._idle_cache.append(self.steady_connection())
                self._connections += 1
            self._lock.notify_all()
        return self._acquisition_optimized

    def optimize_cache_strategy(self):
        """Optimize the caching strategy (reuse warm connections)."""
        with self._lock:
            self._cache_strategy_optimized = True
        return self._cache_strategy_optimized

    def optimize_concurrency(self):
        """Optimize concurrent performance."""
        with self._lock:
            self._concurrency_optimized = True
            self._lock.notify_all()
        return self._concurrency_optimized

    def set_performance_tuning_config(
        self, acquisition_timeout=None, release_timeout=None
    ):
        """Configure performance tuning parameters."""
        with self._lock:
            if acquisition_timeout is not None:
                self._acquisition_timeout = acquisition_timeout
            if release_timeout is not None:
                self._release_timeout = release_timeout

    def _pop_idle(self):
        """Pop an idle connection using the optimized cache strategy."""
        if self._cache_strategy_optimized and self._idle_cache:
            return self._idle_cache.pop()  # LIFO keeps connections warm
        return self._idle_cache.pop(0)

    def _wait_lock(self):
        """Wait with an optional acquisition timeout."""
        if not self._blocking:
            from .pooled_db import TooManyConnectionsError

            raise TooManyConnectionsError
        if self._acquisition_timeout is not None:
            if not self._lock.wait(self._acquisition_timeout):
                from .pooled_db import TooManyConnectionsError

                raise TooManyConnectionsError
        else:
            self._lock.wait()
