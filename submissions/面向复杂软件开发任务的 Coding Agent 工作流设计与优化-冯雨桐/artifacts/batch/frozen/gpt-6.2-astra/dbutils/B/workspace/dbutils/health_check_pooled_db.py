"""Periodic validation of idle connections, with immediate on-demand checks."""

from math import isfinite
from threading import Event, Thread
from weakref import ref

from .pooled_db import PooledDB


def _monitor(pool_ref, stopped, interval):
    while not stopped.wait(interval):
        pool = pool_ref()
        if pool is None:
            break
        pool.health_check()
        del pool  # The sleeping worker must not keep the pool alive.


class HealthCheckPooledDB(PooledDB):
    def __init__(self, *args, health_check_interval=60, **kwargs):
        if health_check_interval < 0 or not isfinite(health_check_interval):
            raise ValueError('health_check_interval must be finite and nonnegative')
        self._health_check_interval = health_check_interval
        stopped = self._stopped = Event()
        self._monitor_thread = None
        super().__init__(*args, **kwargs)
        if health_check_interval:
            pool_ref = ref(self, lambda _: stopped.set())
            self._monitor_thread = Thread(target=_monitor, daemon=True,
                                          args=(pool_ref, stopped, health_check_interval))
            self._monitor_thread.start()

    @staticmethod
    def _healthy(con):
        raw = con._con
        try:
            if not con._ping_check(0, reconnect=False):
                return False
            if hasattr(raw, 'valid'):
                return bool(raw.valid)
            if not hasattr(raw, 'ping'):
                # DB-API has no mandatory ping. Ask the driver for a usable cursor.
                raw.cursor().close()
            return True
        except Exception:
            return False

    def health_report(self):
        """Count currently healthy and unhealthy idle connections."""
        with self._lock:
            valid = sum(self._healthy(con) for con in self._idle_cache)
            return {'valid_connections': valid, 'invalid_connections': len(self._idle_cache) - valid}

    def auto_cleanup_invalid(self):
        with self._lock:
            healthy = []
            for con in self._idle_cache:
                if self._healthy(con):
                    healthy.append(con)
                else:
                    con._close()
            removed = len(self._idle_cache) - len(healthy)
            self._idle_cache[:] = healthy
            return removed

    def health_check(self):
        return self.auto_cleanup_invalid()

    def close(self):
        self._stopped.set()
        super().close()
        if self._monitor_thread is not None:
            self._monitor_thread.join()
