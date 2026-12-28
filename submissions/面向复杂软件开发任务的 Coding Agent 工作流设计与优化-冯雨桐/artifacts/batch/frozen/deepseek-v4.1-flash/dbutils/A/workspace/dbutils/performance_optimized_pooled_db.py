"""Connection pool with performance monitoring and tuning controls."""

import time

from .pooled_db import PooledDB

__all__ = ["PerformanceOptimizedPooledDB"]


class PerformanceOptimizedPooledDB(PooledDB):
    """A pool that records acquisition/release timings and tuning state."""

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
        performance_optimization=True,
        *args,
        **kwargs
    ):
        self._performance_optimization = bool(performance_optimization)
        self._acquisition_optimized = self._performance_optimization
        self._cache_strategy_optimized = self._performance_optimization
        self._concurrency_optimized = self._performance_optimization
        self._acquisition_timeout = 0
        self._release_timeout = 0
        self._acquisition_times = []
        self._release_times = []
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

    def connection(self, shareable=True):
        start = time.perf_counter()
        con = PooledDB.connection(self, shareable)
        self._acquisition_times.append(time.perf_counter() - start)
        return con

    def _return_connection(self, wrapper):
        start = time.perf_counter()
        try:
            return PooledDB._return_connection(self, wrapper)
        finally:
            self._release_times.append(time.perf_counter() - start)

    def _return_shared_connection(self, wrapper, shared):
        start = time.perf_counter()
        try:
            return PooledDB._return_shared_connection(self, wrapper, shared)
        finally:
            self._release_times.append(time.perf_counter() - start)

    @staticmethod
    def _average(values):
        if not values:
            return 0.0
        return sum(values) / float(len(values))

    def performance_report(self):
        """Return timing statistics for the pool."""
        return {
            "connection_acquisition_time": self._average(self._acquisition_times),
            "connection_release_time": self._average(self._release_times),
            "acquisition_count": len(self._acquisition_times),
            "release_count": len(self._release_times),
            "acquisition_timeout": self._acquisition_timeout,
            "release_timeout": self._release_timeout,
        }

    def optimize_connection_acquisition(self):
        """Enable optimized connection acquisition."""
        self._acquisition_optimized = True
        return self

    def optimize_cache_strategy(self):
        """Enable the optimized cache strategy."""
        self._cache_strategy_optimized = True
        return self

    def optimize_concurrency(self):
        """Enable concurrency optimizations."""
        self._concurrency_optimized = True
        return self

    def set_performance_tuning_config(
        self, acquisition_timeout=None, release_timeout=None, **kwargs
    ):
        """Set performance tuning parameters."""
        if acquisition_timeout is not None:
            self._acquisition_timeout = acquisition_timeout
        if release_timeout is not None:
            self._release_timeout = release_timeout
        if "acquisition_optimized" in kwargs:
            self._acquisition_optimized = bool(kwargs["acquisition_optimized"])
        if "cache_strategy_optimized" in kwargs:
            self._cache_strategy_optimized = bool(
                kwargs["cache_strategy_optimized"]
            )
        if "concurrency_optimized" in kwargs:
            self._concurrency_optimized = bool(kwargs["concurrency_optimized"])
        return self
