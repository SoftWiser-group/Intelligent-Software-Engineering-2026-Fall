"""PooledDB - pool of steady DB-API 2 connections.

Implements a pool of steady, thread-safe DB-API 2 connections with
support for idle caching, connection sharing, blocking waits and
hard limits on the number of connections.

Usage::

    from dbutils.pooled_db import PooledDB
    pool = PooledDB(pgdb, 5, database='mydb')
    db = pool.connection()  # get a connection from the pool
    cursor = db.cursor()
    cursor.execute('select ...')
    cursor.close()
    db.close()  # return the connection to the pool

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

import threading

from .persistent_db import PersistentDB, local
from .steady_db import SteadyDBConnection

__all__ = [
    'PooledDBError',
    'NotSupportedError',
    'InvalidConnectionError',
    'TooManyConnectionsError',
    'PooledDB',
    'SharedDBConnection',
    'PooledSharedDBConnection',
    'PooledDedicatedDBConnection',
    'PersistentDB',
    'local',
]


class PooledDBError(Exception):
    """General PooledDB error."""


class NotSupportedError(PooledDBError):
    """DB-API module not supported by PooledDB."""


class InvalidConnectionError(PooledDBError):
    """Tried to use an invalid (already closed) pooled connection."""


class TooManyConnectionsError(PooledDBError):
    """Tried to exceed the maximum number of connections."""


class PooledDB:
    """Pool for threadsafe DB-API 2 connections.

    After you have created the connection pool, you can use
    connection() to get pooled, steady DB-API 2 connections.
    """

    version = 'DBUtils 3.1.0'

    def __init__(
        self,
        creator,
        mincached=0,
        maxcached=0,
        maxshared=0,
        maxconnections=0,
        blocking=False,
        maxusage=0,
        setsession=None,
        reset=True,
        failures=None,
        ping=1,
        *args,
        **kwargs,
    ):
        """Set up the DB-API 2 connection pool.

        creator: either an arbitrary function returning new DB-API 2
            connection objects or a DB-API 2 compliant database module
        mincached: initial number of idle connections in the pool
            (the default of 0 means no connections are made at startup)
        maxcached: maximum number of idle connections in the pool
            (the default of 0 or None means unlimited pool size)
        maxshared: maximum number of shared connections allowed
            (the default of 0 or None means all connections are dedicated)
            When this maximum number is reached, connections are shared
            if they have been requested as shareable.
        maxconnections: maximum number of connections generally allowed
            (the default of 0 or None means an arbitrary number)
        blocking: determines behavior when exceeding the maximum
            (if this is set to true, block and wait until the number of
            connections decreases, otherwise an error will be reported)
        maxusage: maximum number of reuses of a single connection
            (the default of 0 or None means unlimited reuse)
        setsession: optional list of SQL commands that may serve to
            prepare the session, e.g. ['set datestyle to german', ...]
        reset: how connections should be reset when returned to the pool
            (False or None to rollback transactions started with begin(),
            True to always issue a rollback for safety's sake)
        failures: an optional exception class or a tuple of exception
            classes for which the connection failover shall be activated
        ping: determines when the connection should be checked with ping()
            (0 = None = never, 1 = default = whenever it is requested
            from the pool, 2 = when a cursor is created, 4 = when a query
            is executed, 7 = always, and all other bit combinations)
        args, kwargs: the parameters that shall be passed to the
            creator function or the connect function of the DB-API 2
            module in order to establish the database connection
        """
        try:
            threadsafety = creator.threadsafety
        except AttributeError:
            threadsafety = 2 if callable(creator) else 0
        if not threadsafety:
            raise NotSupportedError('Database module is not thread-safe.')
        try:
            self._creator = creator.connect
        except AttributeError:
            self._creator = creator
        self._args = args
        self._kwargs = kwargs
        self._maxusage = maxusage
        self._setsession = setsession
        self._reset = reset
        self._failures = failures
        self._ping = ping
        self._blocking = blocking
        # connections may only be shared when the module allows it
        if threadsafety < 2:
            maxshared = 0
        if maxcached and maxcached < mincached:
            maxcached = mincached
        if maxconnections:
            if maxconnections < maxcached:
                maxcached = maxconnections
            if maxconnections < maxshared:
                maxshared = maxconnections
        self._mincached = mincached
        self._maxcached = maxcached
        self._maxshared = maxshared
        self._maxconnections = maxconnections
        self._idle_cache = []  # the actual pool of idle connections
        self._shared_cache = []  # the pool of shared connections
        self._lock = threading.Condition()
        self._connections = 0
        # establish an initial pool of idle connections
        for _i in range(mincached):
            self._idle_cache.append(self.steady_connection())

    def steady_connection(self):
        """Get a steady, unpooled DB-API 2 connection."""
        return SteadyDBConnection(
            self._creator,
            self._maxusage,
            self._setsession,
            self._failures,
            self._ping,
            False,
            *self._args,
            **self._kwargs,
        )

    def connection(self, shareable=True):
        """Get a steady, cached DB-API 2 connection from the pool.

        If shareable is set and the underlying DB-API 2 module allows
        it, the connection will be shared with other threads.
        """
        if shareable and self._maxshared:
            with self._lock:
                while (
                    not self._shared_cache
                    and self._maxconnections
                    and self._connections >= self._maxconnections
                ):
                    self._wait_lock()
                if len(self._shared_cache) < self._maxshared:
                    # the shared cache is not full yet; add a connection
                    try:
                        con = self._pop_idle()
                    except IndexError:
                        con = self.steady_connection()
                    else:
                        con._ping_check()
                    con = SharedDBConnection(con)
                    self._connections += 1
                else:
                    # reuse the least shared connection from the cache
                    self._shared_cache.sort(key=lambda c: c.shared)
                    con = self._shared_cache.pop(0)
                con.share()
                self._shared_cache.append(con)
                self._lock.notify()
            return PooledSharedDBConnection(self, con)
        with self._lock:
            while (
                self._maxconnections
                and self._connections >= self._maxconnections
            ):
                self._wait_lock()
            # get a dedicated connection from the idle cache or create one
            try:
                con = self._pop_idle()
            except IndexError:
                con = self.steady_connection()
            else:
                con._ping_check()
            self._connections += 1
        return PooledDedicatedDBConnection(self, con)

    def dedicated_connection(self):
        """Alias for connection(shareable=False)."""
        return self.connection(shareable=False)

    def _pop_idle(self):
        """Pop an idle connection from the cache (FIFO by default)."""
        return self._idle_cache.pop(0)

    def _wait_lock(self):
        """Wait until notified or report an error."""
        if not self._blocking:
            raise TooManyConnectionsError
        self._lock.wait()

    def cache(self, con):
        """Put a dedicated connection back into the idle cache."""
        with self._lock:
            if self._maxcached and len(self._idle_cache) >= self._maxcached:
                # the idle cache is already full; close the connection
                con._close()
            else:
                con._reset(force=bool(self._reset))
                self._idle_cache.append(con)
            self._connections -= 1
            self._lock.notify()

    def unshare(self, con):
        """Decrease the share count of a shared connection.

        When nobody uses the connection any more, it is put back
        into the idle cache (or closed if that cache is full).
        """
        with self._lock:
            con.unshare()
            if not con.shared:
                try:
                    self._shared_cache.remove(con)
                except ValueError:
                    pass
                self.cache(con.con)

    def close(self):
        """Close all idle connections in the pool."""
        with self._lock:
            while self._idle_cache:
                con = self._idle_cache.pop(0)
                con._close()
            self._lock.notify_all()


class SharedDBConnection:
    """Auxiliary class for shared connections.

    Wrapper for a SteadyDBConnection with a share counter, so that
    the pool can always pick the least shared connection.
    """

    def __init__(self, con):
        """Wrap a steady connection for sharing."""
        self.con = con
        self.shared = 0
        self.total_share_count = 0

    def share(self):
        """Increase the share count."""
        self.shared += 1
        self.total_share_count += 1

    def unshare(self):
        """Decrease the share count."""
        self.shared -= 1

    def __lt__(self, other):
        """Compare by the current share count (for sorting)."""
        return self.shared < other.shared


class PooledSharedDBConnection:
    """Auxiliary class for shared connections.

    PooledDB stores SharedDBConnection objects in the shared cache;
    this class is the shareable proxy that is handed out to clients.
    """

    def __init__(self, pool, shared_con):
        """Create a pooled shared connection proxy."""
        self._pool = pool
        self._shared_con = shared_con

    def close(self):
        """Close the shared connection (return it to the pool)."""
        shared_con = self.__dict__.get('_shared_con')
        if shared_con is not None:
            self._pool.unshare(shared_con)
            self._shared_con = None

    def __getattr__(self, name):
        """Delegate all attributes to the shared steady connection."""
        shared_con = self.__dict__.get('_shared_con')
        if shared_con is None:
            raise AttributeError(name)
        return getattr(shared_con.con, name)

    def __enter__(self):
        """Enter the runtime context (the connection itself)."""
        return self

    def __exit__(self, *exc):
        """Return the connection to the pool."""
        self.close()
        return False

    def __del__(self):
        """Return the connection to the pool when garbage collected."""
        try:
            self.close()
        except Exception:  # noqa: BLE001
            pass


class PooledDedicatedDBConnection:
    """Auxiliary proxy class for dedicated pooled connections."""

    def __init__(self, pool, con):
        """Create a pooled dedicated connection proxy."""
        self._pool = pool
        self._steady_con = con

    def close(self):
        """Close the pooled connection (return it to the pool)."""
        con = self.__dict__.get('_steady_con')
        if con is not None:
            self._pool.cache(con)
            self._steady_con = None

    def __getattr__(self, name):
        """Delegate all attributes to the steady connection."""
        con = self.__dict__.get('_steady_con')
        if con is None:
            raise AttributeError(name)
        return getattr(con, name)

    def __enter__(self):
        """Enter the runtime context (the connection itself)."""
        return self

    def __exit__(self, *exc):
        """Return the connection to the pool."""
        self.close()
        return False

    def __del__(self):
        """Return the connection to the pool when garbage collected."""
        try:
            self.close()
        except Exception:  # noqa: BLE001
            pass
