"""A DB-API connection pool with timings and tunable I/O concurrency."""

from threading import Lock
from time import monotonic

from .pooled_db import PooledDB


class PerformanceOptimizedPooledDB(PooledDB):
    """Track acquisition and release times and tune connection reuse."""

    def __init__(self, *args, performance_optimization=False, **kwargs):
        self._acquisition_optimized = bool(performance_optimization)
        self._cache_strategy_optimized = bool(performance_optimization)
        self._concurrency_optimized = bool(performance_optimization)
        self._acquisition_timeout = self._release_timeout = None
        self._metrics_lock = Lock()
        self._metrics = {'acquisition': [0, 0.0], 'release': [0, 0.0]}
        super().__init__(*args, **kwargs)

    def _record(self, phase, start):
        elapsed = monotonic() - start
        with self._metrics_lock:
            stats = self._metrics[phase]
            stats[0] += 1
            stats[1] += elapsed

    def performance_report(self):
        """Report mean elapsed seconds and the number of attempts for each phase."""
        with self._metrics_lock:
            report = {}
            for phase, (count, elapsed) in self._metrics.items():
                report[f'connection_{phase}_time'] = elapsed / count if count else 0.0
                report[f'connection_{phase}_count'] = count
            return report

    def optimize_connection_acquisition(self):
        """Allow new dedicated connections to open in parallel."""
        self._acquisition_optimized = True

    def optimize_cache_strategy(self):
        """Prefer the most recently returned idle connection."""
        self._cache_strategy_optimized = True

    def optimize_concurrency(self):
        """Move dedicated connection preparation and reset outside the pool lock."""
        self._concurrency_optimized = True

    def set_performance_tuning_config(self, acquisition_timeout=None, release_timeout=None):
        """Set pool wait and reset duration limits in seconds. None clears a limit."""
        if any(value is not None and value < 0 for value in (acquisition_timeout, release_timeout)):
            raise ValueError('Timeouts must be nonnegative')
        self._acquisition_timeout = acquisition_timeout
        self._release_timeout = release_timeout

    def _pop_idle(self):
        if self._cache_strategy_optimized:
            return self._idle_cache.pop()
        return super()._pop_idle()

    def _prepare_connection(self, con, shared):
        prepare = super()._prepare_connection
        if shared or not (self._concurrency_optimized or
                          self._acquisition_optimized and con is None):
            return prepare(con, shared)
        self._lock.release()
        try:
            return prepare(con, shared)
        finally:
            self._lock.acquire()

    def _reset_connection(self, con):
        reset = super()._reset_connection
        start = monotonic()
        concurrent = self._concurrency_optimized
        if concurrent:
            self._lock.release()
        try:
            reusable = reset(con)
        finally:
            if concurrent:
                self._lock.acquire()
        limit = self._release_timeout
        return reusable and (limit is None or monotonic() - start <= limit)

    def connection(self, shareable=True, *, timeout=None):
        start = monotonic()
        try:
            return super().connection(shareable, timeout=self._acquisition_timeout
                                      if timeout is None else timeout)
        finally:
            self._record('acquisition', start)

    def cache(self, con, generation=None):
        start = monotonic()
        try:
            super().cache(con, generation)
        finally:
            self._record('release', start)
