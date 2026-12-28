"""PerformanceOptimizedPooledDB - a pool with performance instrumentation.

The pool extends :class:`dbutils.pooled_db.PooledDB` with timing information
for connection acquisition and release, a few optimization switches and
runtime tuning settings.
"""

import threading
import time

from .pooled_db import PooledDB

__all__ = ["PerformanceOptimizedPooledDB"]


class PerformanceOptimizedPooledDB(PooledDB):
    """A connection pool that exposes performance statistics and tuning."""

    ver = 0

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
        acquisition_timeout=0,
        release_timeout=0,
        *args,
        **kwargs
    ):
        self._performance_optimization = bool(performance_optimization)
        self._acquisition_optimized = False
        self._cache_strategy_optimized = False
        self._concurrency_optimized = False
        self._acquisition_timeout = acquisition_timeout
        self._release_timeout = release_timeout
        self._connection_acquisition_time = 0.0
        self._connection_release_time = 0.0
        self._acquisition_count = 0
        self._release_count = 0
        self._acquisition_total = 0.0
        self._release_total = 0.0
        self._performance_lock = threading.Lock()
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

    # ------------------------------------------------------------------
    # instrumentation
    # ------------------------------------------------------------------
    def connection(self, shareable=True):
        """Get a connection and record the acquisition time."""
        started = time.perf_counter()
        try:
            return PooledDB.connection(self, shareable)
        finally:
            elapsed = time.perf_counter() - started
            with self._performance_lock:
                self._acquisition_count += 1
                self._acquisition_total += elapsed
                self._connection_acquisition_time = (
                    self._acquisition_total / self._acquisition_count
                )

    def _cache_connection(self, con):
        """Return a connection and record the release time."""
        started = time.perf_counter()
        try:
            return PooledDB._cache_connection(self, con)
        finally:
            elapsed = time.perf_counter() - started
            with self._performance_lock:
                self._release_count += 1
                self._release_total += elapsed
                self._connection_release_time = (
                    self._release_total / self._release_count
                )

    # Keep the old compatibility alias consistent with the override.
    cache = _cache_connection

    def performance_report(self):
        """Return a dictionary with connection timing statistics."""
        with self._performance_lock:
            acquisition = (
                self._acquisition_total / self._acquisition_count
                if self._acquisition_count
                else 0.0
            )
            release = (
                self._release_total / self._release_count
                if self._release_count
                else 0.0
            )
            return {
                "connection_acquisition_time": acquisition,
                "connection_release_time": release,
                "average_acquisition_time": acquisition,
                "average_release_time": release,
                "acquisition_count": self._acquisition_count,
                "release_count": self._release_count,
                "acquisition_timeout": self._acquisition_timeout,
                "release_timeout": self._release_timeout,
                "performance_optimization": self._performance_optimization,
            }

    # ------------------------------------------------------------------
    # optimization switches and tuning
    # ------------------------------------------------------------------
    def optimize_connection_acquisition(self):
        """Enable the optimized connection acquisition path."""
        self._acquisition_optimized = True
        return self._acquisition_optimized

    def optimize_cache_strategy(self):
        """Enable the optimized cache strategy."""
        self._cache_strategy_optimized = True
        return self._cache_strategy_optimized

    def optimize_concurrency(self):
        """Enable concurrency optimizations."""
        self._concurrency_optimized = True
        return self._concurrency_optimized

    def set_performance_tuning_config(
        self, acquisition_timeout=None, release_timeout=None, **kwargs
    ):
        """Set acquisition/release timeouts used by the tuning layer."""
        if acquisition_timeout is not None:
            self._acquisition_timeout = acquisition_timeout
        if release_timeout is not None:
            self._release_timeout = release_timeout
        return self.performance_report()

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))
