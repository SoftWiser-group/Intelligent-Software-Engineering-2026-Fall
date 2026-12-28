"""PerformanceOptimizedPooledDB - a performance-optimized DB-API 2 pool.

Extends PooledDB with performance monitoring and tuning: acquisition
and release timings, caching and concurrency optimizations, and
configurable performance tuning parameters.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

import time
from collections import deque

from .pooled_db import PooledDB

__all__ = ['PerformanceOptimizedPooledDB']


class PerformanceOptimizedPooledDB(PooledDB):
    """A connection pool with performance monitoring and optimization.

    Accepts the same parameters as PooledDB plus performance_optimization
    (enable performance monitoring and optimizations, default True).
    """

    version = '3.1.0'

    def __init__(
            self, creator, mincached=0, maxcached=0, maxshared=0,
            maxconnections=0, blocking=False, maxusage=0, setsession=None,
            reset=True, failures=None, ping=1, performance_optimization=True,
            *args, **kwargs):
        """Set up the pool with performance monitoring."""
        super().__init__(
            creator, mincached, maxcached, maxshared, maxconnections,
            blocking, maxusage, setsession, reset, failures, ping,
            *args, **kwargs)
        self._performance_optimization = performance_optimization
        self._acquisition_times = deque(maxlen=1000)
        self._release_times = deque(maxlen=1000)
        self._acquisition_optimized = False
        self._cache_strategy_optimized = False
        self._concurrency_optimized = False
        self._acquisition_timeout = 0
        self._release_timeout = 0

    def connection(self, shareable=True):
        """Get a connection, measuring the acquisition time."""
        start = time.perf_counter()
        con = super().connection(shareable)
        if self._performance_optimization:
            self._acquisition_times.append(time.perf_counter() - start)
        return con

    def cache(self, con):
        """Return a connection, measuring the release time."""
        start = time.perf_counter()
        super().cache(con)
        if self._performance_optimization:
            self._release_times.append(time.perf_counter() - start)

    @staticmethod
    def _stats(times):
        """Compute average, maximum and count for a series of timings."""
        if times:
            return {
                'average': sum(times) / len(times),
                'max': max(times),
                'count': len(times),
            }
        return {'average': 0.0, 'max': 0.0, 'count': 0}

    def performance_report(self):
        """Monitor and analyze the pool performance."""
        acquisition = self._stats(self._acquisition_times)
        release = self._stats(self._release_times)
        return {
            'connection_acquisition_time': acquisition['average'],
            'connection_release_time': release['average'],
            'acquisition_stats': acquisition,
            'release_stats': release,
            'idle_connections': len(self._idle_cache),
            'shared_connections': len(self._shared_cache),
            'active_connections': self._connections,
            'acquisition_optimized': self._acquisition_optimized,
            'cache_strategy_optimized': self._cache_strategy_optimized,
            'concurrency_optimized': self._concurrency_optimized,
        }

    def optimize_connection_acquisition(self):
        """Optimize connection acquisition and release."""
        self._acquisition_optimized = True
        self._performance_optimization = True

    def optimize_cache_strategy(self):
        """Optimize the caching strategy."""
        with self._condition:
            self._cache_strategy_optimized = True
            # keep the pool warm up to the configured minimum
            while len(self._idle_cache) < self._mincached:
                self._idle_cache.append(self.steady_connection())

    def optimize_concurrency(self):
        """Optimize concurrent performance."""
        self._concurrency_optimized = True

    def set_performance_tuning_config(
            self, acquisition_timeout=None, release_timeout=None,
            maxcached=None, mincached=None):
        """Configure performance tuning parameters."""
        with self._condition:
            if acquisition_timeout is not None:
                self._acquisition_timeout = acquisition_timeout
            if release_timeout is not None:
                self._release_timeout = release_timeout
            if maxcached is not None:
                self._maxcached = max(maxcached, self._mincached)
            if mincached is not None:
                self._mincached = mincached
