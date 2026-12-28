"""PooledDB - a pool for steady DB-API 2 connections.

Implements a pool of steady, thread-safe, cacheable DB-API 2 connections
with configurable sharing strategies, cache sizes, blocking behavior
and connection reset policies.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

import threading

from .persistent_db import PersistentDB, local  # noqa: F401 (re-exported)
from .steady_db import SteadyDBConnection

__all__ = [
    'PooledDBError', 'NotSupportedError', 'InvalidConnectionError',
    'TooManyConnectionsError', 'PooledDB', 'SharedDBConnection',
    'PooledSharedDBConnection', 'PooledDedicatedDBConnection',
    'PersistentDB', 'local',
]


class PooledDBError(Exception):
    """General PooledDB error."""


class NotSupportedError(PooledDBError):
    """DB-API module not supported by PooledDB."""


class InvalidConnectionError(PooledDBError):
    """The connection is not valid any more."""


class TooManyConnectionsError(PooledDBError):
    """Too many database connections are open."""


class PooledDB:
    """Pool for connections to a database.

    After you have created the connection pool, you can use
    connection() to get pooled, steady DB-API 2 connections.
    """

    version = '3.1.0'

    def __init__(
            self, creator, mincached=0, maxcached=0, maxshared=0,
            maxconnections=0, blocking=False, maxusage=0, setsession=None,
            reset=True, failures=None, ping=1, *args, **kwargs):
        """Set up the DB-API 2 connection pool.

        creator: either an arbitrary function returning new DB-API 2
            connection objects or a DB-API 2 compliant database module
        mincached: initial number of idle connections in the pool
            (the default of 0 means no connections are made at startup)
        maxcached: maximum number of idle connections in the pool
            (the default of 0 or None means unlimited pool size)
        maxshared: maximum number of shared connections allowed
            (the default of 0 or None means all connections are dedicated)
        maxconnections: maximum number of connections generally allowed
            (the default of 0 or None means an arbitrary number)
        blocking: determines behavior when exceeding the maximum
            (if this is set to true, block and wait until the number of
            connections decreases, otherwise an error will be reported)
        maxusage: maximum number of reuses of a single connection
            (the default of 0 or None means unlimited reuse)
        setsession: optional list of SQL commands for session preparation
        reset: how connections should be reset when returned to the pool
            (False or None to rollback transactions started with begin(),
            the default value True always issues a rollback for safety)
        failures: an optional exception class or a tuple of exception
            classes for which the connection failover shall be applied
        ping: an integer determining when the connections should be
            checked with ping() (0 = None = never, 1 = default = whenever
            fetched from the pool, 2 = when a cursor is created,
            4 = when a query is executed, 7 = always)
        args, kwargs: the parameters that shall be passed to the creator
            function or the connection constructor of the DB-API 2 module
        """
        try:
            threadsafety = creator.threadsafety
        except AttributeError:
            try:
                threadsafety = creator.dbapi.threadsafety
            except AttributeError:
                threadsafety = None
        if threadsafety == 0:
            raise NotSupportedError(
                'Database module is not thread-safe.')
        if maxshared and threadsafety is not None and threadsafety < 2:
            raise NotSupportedError(
                'Database module does not support sharing connections.')
        self._creator = creator
        try:
            self._dbapi = creator if hasattr(creator, 'connect') else (
                creator.dbapi if hasattr(creator, 'dbapi') else None)
        except AttributeError:
            self._dbapi = None
        # sanitize the pool parameters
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
        self._idle_cache = []  # the actual pool of idle connections
        self._shared_cache = []  # the cache of shared connections
        # establish an initial pool of idle connections
        for _i in range(mincached):
            self._idle_cache.append(self.steady_connection())

    def steady_connection(self):
        """Get a steady, unpooled DB-API 2 connection."""
        return SteadyDBConnection(
            self._creator, self._maxusage, self._setsession,
            self._failures, self._ping, True,
            *self._args, **self._kwargs)

    def connection(self, shareable=True):
        """Get a steady, cached DB-API 2 connection from the pool.

        If shareable is set and the underlying DB-API 2 allows it,
        then the connection may be shared with other threads.
        """
        if self._maxshared and shareable:
            with self._condition:
                if len(self._shared_cache) < self._maxshared:
                    # a new shared connection can be created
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
                    shared_con = SharedDBConnection(con)
                    self._shared_cache.append(shared_con)
                else:
                    # share the least used shared connection
                    shared_con = min(
                        self._shared_cache, key=lambda con: con.shared)
                    shared_con.share()
                self._condition.notify()
            return PooledSharedDBConnection(self, shared_con)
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
        return PooledDedicatedDBConnection(self, con)

    def dedicated_connection(self):
        """Alias for connection(shareable=False)."""
        return self.connection(False)

    def _wait_lock(self):
        """Wait until notified or report an error.

        Must be called while holding the condition lock.
        """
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
        """Decrease the share count of a shared connection.

        When the last user has returned the connection, it is put
        back into the idle cache.
        """
        with self._condition:
            shared_con.unshare()
            if not shared_con.shared:
                self._shared_cache.remove(shared_con)
                self.cache(shared_con._con)
            self._condition.notify()


class SharedDBConnection:
    """Auxiliary class for shared connections."""

    def __init__(self, con):
        """Create a shared connection wrapper."""
        self._con = con
        self.shared = 1

    def share(self):
        """Increase the share count."""
        self.shared += 1

    def unshare(self):
        """Decrease the share count."""
        self.shared -= 1

    def __getattr__(self, name):
        """Delegate all methods to the underlying connection."""
        return getattr(self._con, name)


class PooledDedicatedDBConnection:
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


class PooledSharedDBConnection:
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
