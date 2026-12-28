"""PooledPg - a pool for steady classic PyGreSQL connections.

Implements a pool of steady, thread-safe, cacheable connections to a
PostgreSQL database using the classic PyGreSQL (pg) module.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

import threading

from .steady_pg import SteadyPgConnection

__all__ = [
    'PooledPgError', 'NotSupportedError', 'InvalidConnectionError',
    'TooManyConnectionsError', 'PooledPg', 'SharedPgConnection',
    'PooledSharedPgConnection', 'PooledDedicatedPgConnection',
]


class PooledPgError(Exception):
    """General PooledPg error."""


class NotSupportedError(PooledPgError):
    """DB-API module not supported by PooledPg."""


class InvalidConnectionError(PooledPgError):
    """The connection is not valid any more."""


class TooManyConnectionsError(PooledPgError):
    """Too many database connections are open."""


class PooledPg:
    """Pool for connections to a PostgreSQL database.

    After you have created the connection pool, you can use
    connection() to get pooled, steady classic PyGreSQL connections.
    """

    version = '3.1.0'

    def __init__(
            self, mincached=0, maxcached=0, maxshared=0,
            maxconnections=0, blocking=False, maxusage=0,
            setsession=None, reset=True, failures=None, ping=1,
            *args, **kwargs):
        """Set up the classic PyGreSQL connection pool.

        mincached: initial number of idle connections in the pool
        maxcached: maximum number of idle connections in the pool
            (0 or None means unlimited pool size)
        maxshared: maximum number of shared connections allowed
            (0 or None means all connections are dedicated)
        maxconnections: maximum number of connections generally allowed
            (0 or None means an arbitrary number)
        blocking: determines behavior when exceeding the maximum
        maxusage: maximum number of reuses of a single connection
        setsession: optional list of SQL commands for session preparation
        reset: how connections should be reset when returned to the pool
        failures: an optional exception class or tuple of exception
            classes for which the connection failover shall be applied
        ping: determines when the connections should be checked
        args, kwargs: the parameters passed to the pg.DB constructor
        """
        if maxcached:
            if maxcached < mincached:
                maxcached = mincached
            if maxshared and maxshared > maxcached:
                maxshared = maxcached
        if maxconnections:
            if maxconnections < maxcached:
                maxconnections = maxcached
            if maxconnections < maxshared:
                maxconnections = maxshared
        self._mincached = mincached
        self._maxcached = maxcached
        self._maxshared = maxshared
        self._maxconnections = maxconnections
        self._blocking = blocking
        self._maxusage = maxusage
        self._setsession = setsession
        self._reset = reset
        self._failures = failures
        self._ping = ping
        self._args, self._kwargs = args, kwargs
        self._condition = threading.Condition()
        self._connections = 0
        self._idle_cache = []
        self._shared_cache = []
        for _i in range(mincached):
            self._idle_cache.append(self.steady_connection())

    def steady_connection(self):
        """Get a steady, unpooled classic PyGreSQL connection."""
        return SteadyPgConnection(
            self._maxusage, self._setsession, self._failures, True,
            *self._args, ping=self._ping, **self._kwargs)

    def connection(self, shareable=True):
        """Get a steady, cached PyGreSQL connection from the pool."""
        if self._maxshared and shareable:
            with self._condition:
                if len(self._shared_cache) < self._maxshared:
                    while (self._maxconnections
                            and self._connections >= self._maxconnections):
                        self._wait_lock()
                    self._connections += 1
                    try:
                        con = self._idle_cache.pop(0)
                    except IndexError:
                        con = self.steady_connection()
                    else:
                        con._ping_check()
                    shared_con = SharedPgConnection(con)
                    self._shared_cache.append(shared_con)
                else:
                    shared_con = min(
                        self._shared_cache, key=lambda con: con.shared)
                    shared_con.share()
                self._condition.notify()
            return PooledSharedPgConnection(self, shared_con)
        with self._condition:
            while (self._maxconnections
                    and self._connections >= self._maxconnections):
                self._wait_lock()
            self._connections += 1
            try:
                con = self._idle_cache.pop(0)
            except IndexError:
                con = self.steady_connection()
            else:
                con._ping_check()
            self._condition.notify()
        return PooledDedicatedPgConnection(self, con)

    def dedicated_connection(self):
        """Alias for connection(shareable=False)."""
        return self.connection(False)

    def _wait_lock(self):
        """Wait until notified or report an error."""
        if not self._blocking:
            raise TooManyConnectionsError(
                'Too many database connections are open.')
        self._condition.wait()

    def cache(self, con):
        """Put a pooled connection back into the idle cache."""
        with self._condition:
            if self._reset:
                try:
                    con._reset()
                except Exception:
                    pass
            if (not self._maxcached
                    or len(self._idle_cache) < self._maxcached):
                self._idle_cache.append(con)
            else:
                con._close()
            self._connections -= 1
            self._condition.notify()

    def unshare(self, shared_con):
        """Decrease the share count of a shared connection."""
        with self._condition:
            shared_con.unshare()
            if not shared_con.shared:
                self._shared_cache.remove(shared_con)
                self.cache(shared_con._con)
            self._condition.notify()


class SharedPgConnection:
    """Auxiliary class for shared connections."""

    def __init__(self, con):
        """Create a shared connection wrapper."""
        self._con = con
        self.shared = 1
        self._lock = threading.Lock()

    def share(self):
        """Increase the share count."""
        self.shared += 1

    def unshare(self):
        """Decrease the share count."""
        self.shared -= 1

    def __getattr__(self, name):
        """Delegate all methods to the underlying connection."""
        return getattr(self._con, name)


class PooledDedicatedPgConnection:
    """Auxiliary proxy class for pooled dedicated connections."""

    def __init__(self, pool, con):
        """Create a pooled dedicated connection."""
        self._pool = pool
        self._con = con

    def close(self):
        """Close the pooled connection (return it to the pool)."""
        if self._con:
            self._pool.cache(self._con)
            self._con = None

    def __getattr__(self, name):
        """Delegate all methods to the steady connection."""
        con = self.__dict__.get('_con')
        if con is None:
            raise InvalidConnectionError('Connection is already closed.')
        return getattr(con, name)

    def __enter__(self):
        """Enter the runtime context of the connection."""
        return self

    def __exit__(self, *exc):
        """Exit the runtime context, returning the connection."""
        self.close()

    def __del__(self):
        """Delete the pooled connection, returning it to the pool."""
        try:
            self.close()
        except Exception:
            pass


class PooledSharedPgConnection:
    """Auxiliary proxy class for pooled shared connections."""

    def __init__(self, pool, shared_con):
        """Create a pooled shared connection."""
        self._pool = pool
        self._shared_con = shared_con

    @property
    def _con(self):
        """Get the underlying steady connection."""
        return self._shared_con._con

    def close(self):
        """Close the pooled connection (unshare it)."""
        if self._shared_con:
            self._pool.unshare(self._shared_con)
            self._shared_con = None

    def __getattr__(self, name):
        """Delegate all methods to the shared connection."""
        shared_con = self.__dict__.get('_shared_con')
        if shared_con is None:
            raise InvalidConnectionError('Connection is already closed.')
        return getattr(shared_con, name)

    def __enter__(self):
        """Enter the runtime context of the connection."""
        return self

    def __exit__(self, *exc):
        """Exit the runtime context, unsharing the connection."""
        self.close()

    def __del__(self):
        """Delete the pooled connection, unsharing it."""
        try:
            self.close()
        except Exception:
            pass
