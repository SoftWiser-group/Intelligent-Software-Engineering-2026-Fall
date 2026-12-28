"""Periodic monitoring and cleanup for idle DB-API connections."""

from threading import Event, Thread
from weakref import ref

from .pooled_db import PooledDB


def _monitor(pool_ref, stop, interval):
    while not stop.wait(interval):
        pool = pool_ref()
        if pool is None:
            return
        with pool._lock:
            if stop.is_set():
                return
            pool.auto_cleanup_invalid()
        del pool


class HealthCheckPooledDB(PooledDB):
    """Probe idle connections and discard unhealthy entries periodically."""

    def __init__(self, *args, health_check_interval=60, **kwargs):
        if health_check_interval is not None and health_check_interval < 0:
            raise ValueError('health_check_interval must be nonnegative')
        self._health_check_interval = health_check_interval
        self._health_stop = None
        super().__init__(*args, **kwargs)
        self._start_monitor()

    def _start_monitor(self):
        with self._lock:
            if self._health_stop is None and self._health_check_interval:
                self._health_stop = Event()
                Thread(target=_monitor, args=(ref(self), self._health_stop,
                                               self._health_check_interval),
                       name='dbutils-health-check', daemon=True).start()

    def connection(self, shareable=True, *, timeout=None):
        self._start_monitor()
        return super().connection(shareable, timeout=timeout)

    @staticmethod
    def _healthy(con):
        if con._closed:
            return False
        try:
            raw = con._con
            if not getattr(raw, 'valid', True) or not getattr(raw, 'status', True):
                return False
            ping = getattr(raw, 'ping', None)
            if callable(ping):
                try:
                    result = ping(False)
                except TypeError:
                    result = ping()
                return result is None or bool(result)
            raw.cursor().close()
            return True
        except Exception:
            return False

    def health_check(self):
        """Return live valid and invalid counts for the idle cache."""
        with self._lock:
            valid = sum(self._healthy(con) for con in self._idle_cache)
            return {'valid_connections': valid,
                    'invalid_connections': len(self._idle_cache) - valid}

    def health_report(self):
        return self.health_check()

    def auto_cleanup_invalid(self):
        """Close unhealthy idle connections and return the number removed."""
        with self._lock:
            healthy, invalid = [], []
            for con in self._idle_cache:
                (healthy if self._healthy(con) else invalid).append(con)
            self._idle_cache[:] = healthy
            for con in invalid:
                con._close()
            if invalid:
                self._lock.notify_all()
            return len(invalid)

    def close(self):
        with self._lock:
            if self._health_stop is not None:
                self._health_stop.set()
                self._health_stop = None
            super().close()
