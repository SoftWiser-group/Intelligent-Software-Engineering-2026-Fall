"""A steady pool that can inspect and remove broken idle connections."""

from math import isfinite
from threading import Event, Thread, TIMEOUT_MAX, current_thread
from weakref import ref

from .pooled_db import PooledDB


class HealthCheckPooledDB(PooledDB):
    """Probe idle connections on demand and from a periodic worker."""

    def __init__(self, *args, health_check_interval=60, **kwargs):
        if health_check_interval is not None:
            health_check_interval = float(health_check_interval)
            if not isfinite(health_check_interval) or not 0 <= health_check_interval <= TIMEOUT_MAX:
                raise ValueError('health_check_interval is outside the supported wait range')
        self._health_check_interval = health_check_interval
        self._health_worker = None
        self._stop_health = None
        super().__init__(*args, **kwargs)
        self._start_health_worker()

    def _start_health_worker(self):
        if self._health_check_interval and self._health_worker is None:
            stop = Event()
            worker = Thread(
                target=self._monitor_idle,
                args=(ref(self), stop, self._health_check_interval),
                name='DBUtils health check',
                daemon=True,
            )
            worker.start()
            self._stop_health = stop
            self._health_worker = worker

    @staticmethod
    def _monitor_idle(pool_ref, stop, interval):
        while not stop.wait(interval):
            pool = pool_ref()
            if pool is None:
                return
            with pool._lock:
                if not stop.is_set():
                    pool._inspect_idle(cleanup=True)
            # Do not keep a pool alive between probes.
            del pool

    def _inspect_idle(self, cleanup=False):
        healthy, unhealthy = [], []
        for con in self._idle_cache:
            (healthy if con._ping_check(reconnect=False) else unhealthy).append(con)
        if cleanup:
            self._idle_cache[:] = healthy
            for con in unhealthy:
                con._close()
        return {'valid_connections': len(healthy), 'invalid_connections': len(unhealthy)}

    def health_check(self):
        """Probe the idle cache and return its valid and invalid counts."""
        with self._lock:
            return self._inspect_idle()

    def auto_cleanup_invalid(self):
        """Probe the idle cache and close invalid connections."""
        with self._lock:
            return self._inspect_idle(cleanup=True)['invalid_connections']

    def health_report(self):
        """Return fresh counts for idle connections."""
        return self.health_check()

    def _take_connection(self):
        if self._health_check_interval == 0:
            self._inspect_idle(cleanup=True)
        con = super()._take_connection()
        self._start_health_worker()
        return con

    def close(self):
        """Stop the health worker and drain the pool."""
        with self._lock:
            worker = self._health_worker
            if worker is not None:
                self._stop_health.set()
                self._health_worker = self._stop_health = None
            super().close()
        if worker is not None and worker is not current_thread():
            worker.join()
