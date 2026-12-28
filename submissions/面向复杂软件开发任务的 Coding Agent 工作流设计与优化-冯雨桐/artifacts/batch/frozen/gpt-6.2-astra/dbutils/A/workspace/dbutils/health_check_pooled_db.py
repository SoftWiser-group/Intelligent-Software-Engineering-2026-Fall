"""Idle-handle health checks and optional periodic repair."""
from threading import Event, Thread
from weakref import ref

from .pooled_db import PooledDB


class HealthCheckPooledDB(PooledDB):
    def __init__(self, creator, *args, health_check_interval=60, **kwargs):
        if health_check_interval is not None and health_check_interval < 0:
            raise ValueError('health_check_interval must be non-negative')
        self._stop = Event()
        super().__init__(creator, *args, **kwargs)
        if health_check_interval:
            pool = ref(self, lambda _: self_stop.set())
            self_stop = self._stop
            Thread(target=self._monitor, args=(pool, self_stop, health_check_interval),
                   daemon=True, name='DBUtils health check').start()

    @staticmethod
    def _monitor(pool_ref, stop, interval):
        while not stop.wait(interval):
            pool = pool_ref()
            if pool is None:
                break
            pool.health_check()
            del pool

    @staticmethod
    def _valid(con):
        try:
            if not con._probe():
                return False
            raw = con._con
            if not hasattr(raw, 'valid') and not hasattr(raw, 'ping'):
                raw.cursor().close()
            return True
        except Exception:
            return False

    def _inspect(self, repair):
        with self._lock:
            for con in self._idle_cache[:]:
                if self._valid(con):
                    continue
                if repair:
                    try:
                        con._replace()
                    except Exception:
                        pass
                    else:
                        if self._valid(con):
                            continue
                self._idle_cache.remove(con)
                con.close()

    def health_check(self):
        self._inspect(True)

    def auto_cleanup_invalid(self):
        self._inspect(False)

    def health_report(self):
        with self._lock:
            valid = sum(self._valid(con) for con in self._idle_cache)
            return {'valid_connections': valid,
                    'invalid_connections': len(self._idle_cache) - valid,
                    'checked_out_connections': self._connections}

    def close(self):
        self._stop.set()
        super().close()
