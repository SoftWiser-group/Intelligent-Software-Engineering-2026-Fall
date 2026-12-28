"""A steady pool with timing metrics and configurable checkout waits."""

from math import isfinite
from threading import Lock, TIMEOUT_MAX
from time import monotonic

from .pooled_db import PooledDB, TooManyConnectionsError


class AcquisitionTimeoutError(TooManyConnectionsError, TimeoutError):
    """The wait for an eligible pool connection timed out."""


_UNSET = object()


def _timeout(value):
    if value is None:
        return None
    value = float(value)
    if not isfinite(value) or value < 0 or value > TIMEOUT_MAX:
        raise ValueError('Timeout must be non-negative and within the thread wait limit')
    return value


class PerformanceOptimizedPooledDB(PooledDB):
    """Measure pool operations and optionally tune cache reuse and waits."""

    def __init__(self, *args, performance_optimization=False,
                 acquisition_timeout=None, release_timeout=None, **kwargs):
        enabled = bool(performance_optimization)
        self._performance_optimization = enabled
        self._acquisition_optimized = enabled
        self._cache_strategy_optimized = enabled
        self._concurrency_optimized = enabled
        self._acquisition_timeout = _timeout(acquisition_timeout)
        self._release_timeout = _timeout(release_timeout)
        self._metrics_lock = Lock()
        self._acquire_count = self._release_count = 0
        self._acquire_seconds = self._release_seconds = 0.0
        self._acquisition_timeouts = self._release_timeouts = 0
        super().__init__(*args, **kwargs)

    def optimize_connection_acquisition(self):
        """Reuse eligible shared connections before opening more."""
        with self._lock:
            self._acquisition_optimized = True
            self._lock.notify_all()

    def optimize_cache_strategy(self):
        """Prefer the idle connection returned most recently."""
        with self._lock:
            self._cache_strategy_optimized = True

    def optimize_concurrency(self):
        """Let other pool operations proceed during a returned lease's rollback."""
        with self._lock:
            self._concurrency_optimized = True

    def set_performance_tuning_config(self, acquisition_timeout=_UNSET, release_timeout=_UNSET):
        """Set the wait limit and release timing threshold in seconds."""
        acquired = _UNSET if acquisition_timeout is _UNSET else _timeout(acquisition_timeout)
        released = _UNSET if release_timeout is _UNSET else _timeout(release_timeout)
        with self._metrics_lock:
            if acquired is not _UNSET:
                self._acquisition_timeout = acquired
            if released is not _UNSET:
                self._release_timeout = released

    def _prefer_shared(self):
        return self._acquisition_optimized

    def _idle_index(self):
        return -1 if self._cache_strategy_optimized else super()._idle_index()

    def _reset_returned(self, con):
        if not self._concurrency_optimized:
            return super()._reset_returned(con)
        self._lock.release()
        try:
            return super()._reset_returned(con)
        finally:
            self._lock.acquire()

    def connection(self, shareable=True):
        """Borrow a connection or raise AcquisitionTimeoutError when the wait expires."""
        start = monotonic()
        timeout = self._acquisition_timeout
        deadline = None if timeout is None else start + timeout
        timed_out = False

        def wait():
            if deadline is None or not self._blocking:
                self._wait_lock()
                return
            remaining = deadline - monotonic()
            if remaining <= 0 or not self._wait_lock(remaining):
                raise AcquisitionTimeoutError('Timed out waiting for a pool connection')

        try:
            return self._acquire(shareable, wait)
        except AcquisitionTimeoutError:
            timed_out = True
            raise
        finally:
            elapsed = monotonic() - start
            with self._metrics_lock:
                self._acquire_count += 1
                self._acquire_seconds += elapsed
                self._acquisition_timeouts += timed_out

    def _measure_release(self, release, entry, generation):
        start = monotonic()
        timeout = self._release_timeout
        try:
            return release(entry, generation)
        finally:
            elapsed = monotonic() - start
            with self._metrics_lock:
                self._release_count += 1
                self._release_seconds += elapsed
                self._release_timeouts += timeout is not None and elapsed > timeout

    def cache(self, con, generation=None):
        return self._measure_release(super().cache, con, generation)

    def unshare(self, shared, generation=None):
        return self._measure_release(super().unshare, shared, generation)

    def performance_report(self):
        """Return average operation times in seconds, counters, and tuning options."""
        with self._lock, self._metrics_lock:
            return {
                'connection_acquisition_time': self._acquire_seconds / max(1, self._acquire_count),
                'connection_release_time': self._release_seconds / max(1, self._release_count),
                'acquisition_count': self._acquire_count,
                'release_count': self._release_count,
                'acquisition_timeouts': self._acquisition_timeouts,
                'release_timeouts': self._release_timeouts,
                'acquisition_timeout': self._acquisition_timeout,
                'release_timeout': self._release_timeout,
                'acquisition_optimized': self._acquisition_optimized,
                'cache_strategy_optimized': self._cache_strategy_optimized,
                'concurrency_optimized': self._concurrency_optimized,
                'performance_optimization': self._performance_optimization,
            }
