"""PooledDB - pooling for DB-API 2 connections.

This module implements a thread-safe pool of DB-API 2 connections.  A pool
can be shared by many threads.  Connections are returned to the pool by
calling their ``close`` method.
"""

import threading

from . import steady_db
from .persistent_db import PersistentDB, local

__all__ = [
    "PooledDBError",
    "NotSupportedError",
    "InvalidConnectionError",
    "TooManyConnectionsError",
    "SharedDBConnection",
    "PooledDB",
    "PersistentDB",
    "local",
]


class PooledDBError(Exception):
    """General PooledDB error."""


class NotSupportedError(PooledDBError):
    """The database module is not supported by PooledDB."""


class InvalidConnectionError(PooledDBError):
    """The connection is invalid."""


class TooManyConnectionsError(PooledDBError):
    """The maximum number of connections has been reached."""


class SharedDBCursor:
    """A cursor on a shared pooled connection."""

    ver = 0

    def __init__(self, owner, cursor):
        self._owner = owner
        self._cursor = cursor
        self._closed = False

    def close(self):
        if not self._closed:
            self._closed = True
            try:
                self._cursor.close()
            except Exception:
                pass
            self._owner._cursor_closed()

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(self._cursor, name)

    def __iter__(self):
        return iter(self._cursor)

    def __next__(self):
        return next(self._cursor)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False


class SharedDBConnection:
    """A wrapper around a pooled connection that may be shared.

    Several callers may use the same shared connection at the same time.  The
    connection is only put back into the idle cache after all users and all
    cursors have released it.
    """

    ver = 0

    def __init__(self, con, maxshared=0):
        self._con = con
        self._maxshared = maxshared
        self._shared = 0
        self._open_cursors = 0
        self._released = False
        try:
            con._shared_owner = self
        except Exception:
            pass

    def cursor(self, *args, **kwargs):
        cursor = self._con.cursor(*args, **kwargs)
        self._open_cursors += 1
        return SharedDBCursor(self, cursor)

    def close(self):
        if self._shared > 0:
            self._shared -= 1
        if self._shared <= 0 and self._open_cursors <= 0:
            self._release()

    def _cursor_closed(self):
        if self._open_cursors > 0:
            self._open_cursors -= 1
        if self._shared <= 0 and self._open_cursors <= 0:
            self._release()

    def _release(self):
        if self._released:
            return
        self._released = True
        self._con._pool._release_shared(self)

    def commit(self):
        return self._con.commit()

    def rollback(self):
        return self._con.rollback()

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(self._con, name)

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))


class PooledDB:
    """Pool of DB-API 2 connections."""

    ver = 0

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
        **kwargs
    ):
        """Constructor for a pooled DB-API 2 connection."""
        if getattr(creator, "threadsafety", 1) < 1:
            raise NotSupportedError("Database module is not thread-safe")
        mincached = max(int(mincached or 0), 0)
        maxcached = max(int(maxcached or 0), 0)
        maxshared = max(int(maxshared or 0), 0)
        maxconnections = max(int(maxconnections or 0), 0)
        if maxusage is None or maxusage <= 0:
            maxusage = 0
        if maxconnections and maxcached and maxcached > maxconnections:
            maxconnections = maxcached
        if maxconnections and mincached > maxconnections:
            maxconnections = mincached

        self._creator = creator
        self._mincached = mincached
        self._maxcached = maxcached
        self._maxshared = maxshared
        self._maxconnections = maxconnections
        self._blocking = bool(blocking)
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._reset = reset
        self._failures = failures
        self._ping = ping
        self._args = args
        self._kwargs = kwargs
        self._idle_cache = []
        self._shared_cache = []
        self._connections = 0
        self._closed = False
        self._lock = threading.Condition()

        for _ in range(self._mincached):
            con = self._create_connection()
            con._in_pool = True
            self._idle_cache.append(con)

    # ------------------------------------------------------------------
    # creation and destruction
    # ------------------------------------------------------------------
    def _create_steady_connection(self):
        """Create a new steady connection for this pool."""
        con = steady_db.connect(
            self._creator,
            self._maxusage,
            self._setsession,
            self._failures,
            True,
            *self._args,
            **self._kwargs
        )
        return con

    def _create_connection(self):
        """Create a new pooled connection and account for it."""
        con = self._create_steady_connection()
        con._pool = self
        con._in_pool = False
        con._ping = self._ping
        if self._setsession:
            con._setsession_sql = self._setsession
        self._connections += 1
        return con

    def _discard_connection(self, con):
        """Actually close a connection and remove it from the pool."""
        if con is None:
            return
        con._pool = None
        con._in_pool = False
        con._usage = 0
        try:
            con._close_raw()
        except Exception:
            pass
        if self._connections > 0:
            self._connections -= 1

    # ------------------------------------------------------------------
    # acquiring and returning connections
    # ------------------------------------------------------------------
    def _can_create_connection(self):
        """Return whether another connection may be opened."""
        return (
            not self._maxconnections
            or self._connections < self._maxconnections
        )

    def _wait_for_connection(self):
        """Wait until an idle connection or room for a new one is available."""
        while not self._idle_cache and not self._can_create_connection():
            if not self._blocking:
                raise TooManyConnectionsError("Too many connections")
            self._lock.wait()

    def _validate_idle_connection(self, con):
        """Validate an idle connection when ping-on-request is enabled."""
        if not self._ping & 1:
            return con
        if self._is_usable(con):
            return con
        try:
            con._ping_check(1, reconnect=True)
        except Exception:
            pass
        if self._is_usable(con):
            return con
        con._in_pool = False
        self._discard_connection(con)
        return None

    def _pop_idle_connection(self):
        """Pop and validate an idle connection (lock must be held)."""
        while self._idle_cache:
            con = self._idle_cache.pop(0)
            con._in_pool = False
            con = self._validate_idle_connection(con)
            if con is not None:
                return con
        return None

    def _get_dedicated_connection(self):
        with self._lock:
            while True:
                con = self._pop_idle_connection()
                if con is not None:
                    return con
                if self._can_create_connection():
                    return self._create_connection()
                self._wait_for_connection()

    def _get_shared_connection(self):
        with self._lock:
            if self._shared_cache:
                shared = self._shared_cache[0]
                shared._shared += 1
                return shared
            # No shared connection exists yet.  Reuse a validated idle one
            # or create a new connection if the limit allows.
            while True:
                con = self._pop_idle_connection()
                if con is not None:
                    break
                if self._can_create_connection():
                    con = self._create_connection()
                    break
                self._wait_for_connection()
            shared = SharedDBConnection(con, self._maxshared)
            shared._shared = 1
            self._shared_cache.append(shared)
            return shared

    def connection(self, shareable=True):
        """Get a connection from the pool.

        If *shareable* is true and shared connections are enabled, a shared
        connection is returned when possible.
        """
        if self._closed:
            raise PooledDBError("The connection pool is closed")
        if shareable and self._maxshared:
            return self._get_shared_connection()
        return self._get_dedicated_connection()

    def dedicated_connection(self):
        """Get a dedicated (non-shared) connection from the pool."""
        return self.connection(shareable=False)

    def _is_usable(self, con):
        try:
            return bool(con._is_valid())
        except Exception:
            return False

    def _cache_connection(self, con):
        """Return a dedicated connection to the pool."""
        if con is None or getattr(con, "_in_pool", False):
            return
        with self._lock:
            if self._closed:
                self._discard_connection(con)
                return
            usable = self._is_usable(con)
            if not usable and self._ping:
                try:
                    con._ping_check(self._ping, reconnect=True)
                    usable = self._is_usable(con)
                except Exception:
                    usable = False
            if (
                not usable
                or (con._maxusage and con._usage >= con._maxusage)
                or (self._maxcached and len(self._idle_cache) >= self._maxcached)
            ):
                self._discard_connection(con)
                self._lock.notify_all()
                return
            if self._reset:
                try:
                    con.rollback()
                except Exception:
                    self._discard_connection(con)
                    self._lock.notify_all()
                    return
            con._in_pool = True
            self._idle_cache.append(con)
            self._lock.notify_all()

    # Compatibility with older DBUtils releases.
    cache = _cache_connection

    def _release_shared(self, shared):
        """Release a shared connection after its last cursor was closed."""
        with self._lock:
            try:
                self._shared_cache.remove(shared)
            except ValueError:
                pass
            con = shared._con
            if self._closed or not self._is_usable(con):
                self._discard_connection(con)
                self._lock.notify_all()
                return
            if con._maxusage and con._usage >= con._maxusage:
                self._discard_connection(con)
                self._lock.notify_all()
                return
            if self._reset:
                try:
                    con.rollback()
                except Exception:
                    self._discard_connection(con)
                    self._lock.notify_all()
                    return
            con._in_pool = True
            self._idle_cache.append(con)
            self._lock.notify_all()

    def close(self):
        """Close all connections in the pool."""
        with self._lock:
            self._closed = True
            for con in list(self._idle_cache):
                self._discard_connection(con)
            self._idle_cache[:] = []
            for shared in list(self._shared_cache):
                self._discard_connection(shared._con)
            self._shared_cache[:] = []
            self._lock.notify_all()

    @property
    def connections(self):
        """Number of connections currently managed by the pool."""
        return self._connections

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))
