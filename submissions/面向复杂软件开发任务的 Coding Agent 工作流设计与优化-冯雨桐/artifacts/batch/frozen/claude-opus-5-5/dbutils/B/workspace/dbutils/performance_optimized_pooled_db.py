"""PerformanceOptimizedPooledDB - a PooledDB with timing and tuning.

Usage::

    from dbutils.performance_optimized_pooled_db import (
        PerformanceOptimizedPooledDB)

    pool = PerformanceOptimizedPooledDB(pgdb, mincached=5, blocking=True)
    pool.set_performance_tuning_config(acquisition_timeout=10)
    report = pool.performance_report()

The tuning switches change pool behavior as follows:

- optimize_connection_acquisition(): reuse the most recently returned
  (warm) idle connection first.
- optimize_cache_strategy(): only roll back connections on return if a
  transaction was started with begin(). This saves a round trip per
  return, but uncommitted work done without begin() is not rolled back.
- optimize_concurrency(): share connections between threads if the
  database module supports it (threadsafety > 1) and maxshared was 0.

acquisition_timeout limits how long a blocking pool waits for a free
connection before raising TooManyConnectionsError. release_timeout limits
how long returning a connection waits for the pool lock; on timeout, the
connection is closed instead of being cached.
"""

import time
from threading import Lock

from .pooled_db import PooledDB, TooManyConnectionsError

__all__ = ['PerformanceOptimizedPooledDB']


class _Timing:
    """Thread-safe running statistics of durations in seconds."""

    def __init__(self):
        self._lock = Lock()
        self.count = 0
        self.total = 0.0
        self.max = 0.0

    def add(self, seconds):
        with self._lock:
            self.count += 1
            self.total += seconds
            self.max = max(self.max, seconds)

    def as_dict(self):
        with self._lock:
            avg = self.total / self.count if self.count else 0.0
            return {'count': self.count, 'average': avg, 'max': self.max,
                    'total': self.total}


class PerformanceOptimizedPooledDB(PooledDB):
    """Connection pool with performance statistics and tuning options."""

    def __init__(self, creator, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=None,
                 setsession=None, reset=True, failures=None, ping=1,
                 *args, performance_optimization=False,
                 acquisition_timeout=None, release_timeout=None, **kwargs):
        """Set up the pool.

        performance_optimization: if true, enable all tuning switches
        acquisition_timeout, release_timeout: see the module docstring
            (None means wait without limit)
        All other parameters are the same as for PooledDB.
        """
        self._acquisition_time = _Timing()
        self._release_time = _Timing()
        self._acquisition_optimized = False
        self._cache_strategy_optimized = False
        self._concurrency_optimized = False
        self._acquisition_timeout = None
        self._release_timeout = None
        self._wait_deadline = None
        self.set_performance_tuning_config(
            acquisition_timeout, release_timeout)
        super().__init__(
            creator, mincached, maxcached, maxshared, maxconnections,
            blocking, maxusage, setsession, reset, failures, ping,
            *args, **kwargs)
        self._configured_reset = self._reset
        if performance_optimization:
            self.optimize_connection_acquisition()
            self.optimize_cache_strategy()
            self.optimize_concurrency()

    def performance_report(self):
        """Return timing statistics and the current pool state."""
        with self._lock:
            state = {
                'idle_connections': len(self._idle_cache),
                'connections_in_use': self._connections,
                'shared_connections': len(getattr(
                    self, '_shared_cache', ())),
            }
        return {
            'connection_acquisition_time': self._acquisition_time.as_dict(),
            'connection_release_time': self._release_time.as_dict(),
            'acquisition_optimized': self._acquisition_optimized,
            'cache_strategy_optimized': self._cache_strategy_optimized,
            'concurrency_optimized': self._concurrency_optimized,
            **state,
        }

    def optimize_connection_acquisition(self, enabled=True):
        """Reuse the most recently returned idle connection first."""
        self._acquisition_optimized = bool(enabled)

    def optimize_cache_strategy(self, enabled=True):
        """Skip the rollback on return unless begin() was used."""
        with self._lock:
            self._cache_strategy_optimized = bool(enabled)
            self._reset = False if enabled else self._configured_reset

    def optimize_concurrency(self, enabled=True):
        """Share connections between threads where the module allows it.

        Has no effect if the database module has threadsafety < 2 or if
        maxshared has been configured explicitly.
        """
        with self._lock:
            if enabled and self._threadsafety > 1 and not self._maxshared:
                self._maxshared = self._maxconnections or self._maxcached or 1
                self._shared_cache = []
                self._concurrency_optimized = True
            elif not enabled and self._concurrency_optimized:
                self._maxshared = 0  # existing shares drain via unshare()
                self._concurrency_optimized = False

    def set_performance_tuning_config(
            self, acquisition_timeout=None, release_timeout=None):
        """Set the acquisition and release timeouts in seconds."""
        for name, value in (('acquisition_timeout', acquisition_timeout),
                            ('release_timeout', release_timeout)):
            if value is not None and value < 0:
                raise ValueError(f"'{name}' must not be negative.")
        self._acquisition_timeout = acquisition_timeout
        self._release_timeout = release_timeout

    def connection(self, shareable=True):
        """Get a connection and record the time it took."""
        start = time.perf_counter()
        with self._lock:
            if self._acquisition_timeout is not None:
                self._wait_deadline = time.monotonic() + (
                    self._acquisition_timeout)
            try:
                con = super().connection(shareable)
            finally:
                self._wait_deadline = None
        self._acquisition_time.add(time.perf_counter() - start)
        return con

    def _wait_lock(self):
        """Wait until notified, honoring the acquisition timeout."""
        if not self._blocking:
            raise TooManyConnectionsError
        deadline = self._wait_deadline
        if deadline is None:
            self._lock.wait()
            return
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not self._lock.wait(remaining):
            raise TooManyConnectionsError

    def _pop_idle(self):
        """Take the warmest idle connection if acquisition is optimized."""
        if self._acquisition_optimized:
            return self._idle_cache.pop()
        return super()._pop_idle()

    def cache(self, con):
        """Return a connection to the pool and record the time it took."""
        start = time.perf_counter()
        timeout = self._release_timeout
        if timeout is None or self._lock.acquire(timeout=timeout):
            try:
                super().cache(con)
            finally:
                if timeout is not None:
                    self._lock.release()
        else:  # pool is congested, do not wait for caching
            con.close()
            with self._lock:
                self._connections -= 1
                self._lock.notify()
        self._release_time.add(time.perf_counter() - start)
