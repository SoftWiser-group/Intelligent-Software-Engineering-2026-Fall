"""HealthCheckPooledDB - a PooledDB that verifies its idle connections.

Usage::

    from dbutils.health_check_pooled_db import HealthCheckPooledDB

    pool = HealthCheckPooledDB(pgdb, mincached=5, health_check_interval=60)
    pool.health_check()          # replace dead idle connections
    report = pool.health_report()

A connection counts as valid if it is open, answers ping() (when the
driver supports it) and can open a cursor. Checks run when called
explicitly and, if health_check_interval is set, automatically on
connection() once the interval has passed. No background thread is used.
"""

import time

from .pooled_db import PooledDB

__all__ = ['HealthCheckPooledDB']


def _is_alive(con):
    """Check whether a steady connection can still be used."""
    if not con.valid:
        return False
    raw = con._con
    try:
        alive = raw.ping()
    except (AttributeError, NotImplementedError, TypeError):
        alive = None  # ping() not supported
    except Exception:
        return False
    if alive is False:
        return False
    try:
        raw.cursor().close()
    except Exception:
        return False
    return True


class HealthCheckPooledDB(PooledDB):
    """Connection pool with health checks for idle connections."""

    def __init__(self, creator, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=None,
                 setsession=None, reset=True, failures=None, ping=1,
                 *args, health_check_interval=0, **kwargs):
        """Set up the pool.

        health_check_interval: seconds between automatic health checks
            performed on connection() (0 or None disables them).
        All other parameters are the same as for PooledDB.
        """
        if health_check_interval and health_check_interval < 0:
            raise ValueError("'health_check_interval' must not be negative.")
        self._health_check_interval = health_check_interval or 0
        self._last_health_check = time.monotonic()
        self._valid_count = self._invalid_count = 0
        self._replaced_count = 0
        super().__init__(
            creator, mincached, maxcached, maxshared, maxconnections,
            blocking, maxusage, setsession, reset, failures, ping,
            *args, **kwargs)

    def connection(self, shareable=True):
        """Get a connection, running a due health check first."""
        interval = self._health_check_interval
        if interval and time.monotonic() - self._last_health_check >= interval:
            self.health_check()
        return super().connection(shareable)

    def _check_idle(self, replace):
        """Check the idle cache; drop dead connections, optionally replace.

        Returns the numbers of valid and invalid connections found.
        """
        with self._lock:
            valid, invalid = [], 0
            for con in self._idle_cache:
                if _is_alive(con):
                    valid.append(con)
                else:
                    invalid += 1
                    con._close()
            if replace:
                for _ in range(invalid):
                    try:
                        valid.append(self.steady_connection())
                    except Exception:  # database still unreachable
                        break
                    self._replaced_count += 1
            self._idle_cache[:] = valid
            self._valid_count = len(valid)
            self._invalid_count = invalid
            self._last_health_check = time.monotonic()
        return len(valid), invalid

    def health_check(self):
        """Check all idle connections and replace the dead ones.

        Returns the number of connections that were found dead.
        """
        return self._check_idle(replace=True)[1]

    def auto_cleanup_invalid(self):
        """Remove dead idle connections, then refill up to mincached.

        Returns the number of removed connections.
        """
        removed = self._check_idle(replace=False)[1]
        with self._lock:
            while len(self._idle_cache) < self._mincached:
                try:
                    self._idle_cache.append(self.steady_connection())
                except Exception:
                    break
        return removed

    def health_report(self):
        """Return a dict describing the result of the last health check."""
        with self._lock:
            return {
                'valid_connections': self._valid_count,
                'invalid_connections': self._invalid_count,
                'replaced_connections': self._replaced_count,
                'idle_connections': len(self._idle_cache),
                'connections_in_use': self._connections,
                'last_check': self._last_health_check,
                'health_check_interval': self._health_check_interval,
            }
