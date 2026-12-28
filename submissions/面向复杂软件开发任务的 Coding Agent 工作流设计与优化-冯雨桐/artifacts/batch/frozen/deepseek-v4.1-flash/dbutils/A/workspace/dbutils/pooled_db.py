"""Pooled DB-API 2 connections.

``PooledDB`` maintains a cache of idle connections and hands out either
dedicated or shared connections to its callers.  Every connection is
wrapped in :class:`~dbutils.steady_db.SteadyDBConnection`, so broken
connections are reopened transparently.
"""

from threading import Condition

from .persistent_db import PersistentDB, PersistentDBError, local
from .steady_db import (
    InvalidConnectionError as SteadyInvalidConnectionError,
    SteadyDBConnection,
)

__all__ = [
    "InvalidConnectionError",
    "NotSupportedError",
    "PooledDB",
    "PooledDBError",
    "PooledDedicatedDBConnection",
    "PooledSharedDBConnection",
    "SharedDBConnection",
    "TooManyConnectionsError",
    "PersistentDB",
    "PersistentDBError",
    "local",
]


class PooledDBError(Exception):
    """Generic exception for pooled database connections."""


class NotSupportedError(PooledDBError):
    """The database module or requested feature is not supported."""


class TooManyConnectionsError(PooledDBError):
    """The maximum number of database connections has been reached."""


class InvalidConnectionError(PooledDBError, SteadyInvalidConnectionError):
    """A connection in the pool is invalid or already closed."""


class SharedDBConnection:
    """Bookkeeping object for a connection shared by several callers."""

    def __init__(self, con):
        self.con = con
        self.shared = 0

    def __lt__(self, other):
        try:
            return self.shared < other.shared
        except AttributeError:
            return NotImplemented

    def __repr__(self):
        return "<SharedDBConnection shared=%d con=%r>" % (self.shared, self.con)


class _PooledConnection:
    """Common proxy for a connection handed out by a pool."""

    def __init__(self, pool, con):
        self._pool = pool
        self._steady = con
        self._closed = False

    @property
    def _con(self):
        return self._steady._con

    @_con.setter
    def _con(self, con):
        self._steady._con = con

    @property
    def valid(self):
        return not self._closed and bool(self._steady.valid)

    @property
    def closed(self):
        return self._closed

    def cursor(self, *args, **kwargs):
        if self._closed:
            raise InvalidConnectionError("The pooled connection is closed")
        return self._steady.cursor(*args, **kwargs)

    def begin(self):
        if self._closed:
            raise InvalidConnectionError("The pooled connection is closed")
        return self._steady.begin()

    def commit(self):
        if self._closed:
            raise InvalidConnectionError("The pooled connection is closed")
        return self._steady.commit()

    def rollback(self):
        if self._closed:
            raise InvalidConnectionError("The pooled connection is closed")
        return self._steady.rollback()

    def end(self):
        if self._closed:
            raise InvalidConnectionError("The pooled connection is closed")
        return self._steady.end()

    def reset(self):
        if self._closed:
            raise InvalidConnectionError("The pooled connection is closed")
        return self._steady.reset()

    def ping(self):
        if self._closed:
            return False
        return self._steady.ping()

    @property
    def threadsafety(self):
        return self._steady.threadsafety

    def _return_to_pool(self):
        raise NotImplementedError

    def close(self):
        if self._closed:
            return
        self._closed = True
        self._return_to_pool()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            try:
                self.commit()
            finally:
                self.close()
        else:
            try:
                self.rollback()
            except Exception:
                pass
            self.close()
        return False

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        steady = self.__dict__.get("_steady")
        if steady is None:
            raise AttributeError(name)
        if name in ("_pool",):
            raise AttributeError(name)
        return getattr(steady, name)

    def __del__(self):
        try:
            if not self.__dict__.get("_closed", True):
                self.close()
        except Exception:
            pass

    def __repr__(self):
        state = "closed" if self._closed else "open"
        return "<%s %s at 0x%x>" % (
            self.__class__.__name__,
            state,
            id(self),
        )


class PooledDedicatedDBConnection(_PooledConnection):
    """A dedicated connection borrowed from a pool."""

    def _return_to_pool(self):
        self._pool._return_connection(self)


class PooledSharedDBConnection(_PooledConnection):
    """A connection shared with other callers of a pool."""

    def __init__(self, pool, shared):
        _PooledConnection.__init__(self, pool, shared.con)
        self._shared = shared

    def _return_to_pool(self):
        self._pool._return_shared_connection(self, self._shared)


class PooledDB:
    """A pool of stable DB-API 2 database connections."""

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
        for name, value in (
            ("mincached", mincached),
            ("maxcached", maxcached),
            ("maxshared", maxshared),
            ("maxconnections", maxconnections),
        ):
            if not isinstance(value, int):
                raise TypeError("%s must be an integer" % name)
            if value < 0:
                raise ValueError("%s must not be negative" % name)
        # Silently cap mutually inconsistent sizing options.  This keeps
        # configuration files portable when a deployment lowers the total
        # connection limit without also editing every cache setting.
        if maxconnections:
            if maxshared > maxconnections:
                maxshared = maxconnections
            if maxcached and maxcached > maxconnections:
                maxcached = maxconnections
            if mincached > maxconnections:
                mincached = maxconnections
        if maxcached and mincached > maxcached:
            mincached = maxcached

        threadsafety = getattr(creator, "threadsafety", None)
        if threadsafety is not None and threadsafety < 1:
            raise NotSupportedError("Database module is not thread-safe.")

        self._creator = creator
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
        self._args = args
        self._kwargs = kwargs
        self._idle_cache = []
        self._shared_cache = {}
        self._connections = 0
        self._closed = False
        self._lock = Condition()

        if mincached:
            self._fill_cache()

    # -- creation and cache maintenance --------------------------------

    def _create_connection(self):
        """Create one stable connection for the pool."""
        return SteadyDBConnection(
            self._creator,
            self._maxusage,
            self._setsession,
            self._failures,
            True,
            *self._args,
            ping=self._ping,
            **self._kwargs
        )

    def _create(self):
        """Compatibility alias for creating a single stable connection."""
        return self._create_connection()

    def _fill_cache(self):
        with self._lock:
            while (
                len(self._idle_cache) < self._mincached
                and (
                    not self._maxconnections
                    or self._connections < self._maxconnections
                )
            ):
                con = self._create_connection()
                self._idle_cache.append(con)
                self._connections += 1

    def _discard_connection(self, con, shared=None):
        try:
            con._close()
        except Exception:
            pass
        self._connections = max(0, self._connections - 1)
        if shared is not None:
            self._shared_cache.pop(id(shared.con), None)

    def _connection_is_usable(self, con):
        try:
            return bool(con.valid) and not getattr(con, "closed", False)
        except Exception:
            return False

    def _checkout_ping(self, con):
        if self._ping & 1:
            try:
                con._ping_check()
            except Exception:
                return False
        return True

    # -- public connection acquisition ---------------------------------

    def connection(self, shareable=True):
        """Get a connection from the pool."""
        with self._lock:
            if self._closed:
                raise PooledDBError("The connection pool is closed")
            if shareable and self._maxshared:
                return self._get_shared_connection()
            return self._get_dedicated_connection()

    def dedicated_connection(self):
        """Get a dedicated (non-shared) connection from the pool."""
        return self.connection(shareable=False)

    def _get_dedicated_connection(self):
        while True:
            while self._idle_cache:
                con = self._idle_cache.pop(0)
                if self._connection_is_usable(con) and self._checkout_ping(con):
                    return PooledDedicatedDBConnection(self, con)
                self._discard_connection(con)
                self._lock.notify_all()

            if (
                not self._maxconnections
                or self._connections < self._maxconnections
            ):
                con = self._create_connection()
                self._connections += 1
                return PooledDedicatedDBConnection(self, con)

            if not self._blocking:
                raise TooManyConnectionsError(
                    "The maximum number of database connections is reached"
                )
            self._lock.wait()

    def _get_shared_connection(self):
        while True:
            # Prefer the shared connection with the fewest active users.
            shared_connections = sorted(self._shared_cache.values())
            for shared in shared_connections:
                con = shared.con
                if not self._connection_is_usable(con):
                    self._discard_connection(con, shared)
                    self._lock.notify_all()
                    continue
                if not self._checkout_ping(con):
                    self._discard_connection(con, shared)
                    self._lock.notify_all()
                    continue
                shared.shared += 1
                return PooledSharedDBConnection(self, shared)

            # An idle dedicated connection can be promoted to a shared
            # connection without increasing the total connection count.
            while self._idle_cache:
                con = self._idle_cache.pop(0)
                if self._connection_is_usable(con) and self._checkout_ping(con):
                    shared = SharedDBConnection(con)
                    self._shared_cache[id(con)] = shared
                    shared.shared = 1
                    return PooledSharedDBConnection(self, shared)
                self._discard_connection(con)
                self._lock.notify_all()

            has_capacity = (
                not self._maxconnections
                or self._connections < self._maxconnections
            )
            if has_capacity and len(self._shared_cache) < self._maxshared:
                con = self._create_connection()
                self._connections += 1
                shared = SharedDBConnection(con)
                self._shared_cache[id(con)] = shared
                shared.shared = 1
                return PooledSharedDBConnection(self, shared)

            # If all shared slots are occupied, a dedicated connection
            # is a perfectly valid fallback when capacity is available.
            if has_capacity:
                con = self._create_connection()
                self._connections += 1
                return PooledDedicatedDBConnection(self, con)

            if not self._blocking:
                raise TooManyConnectionsError(
                    "The maximum number of database connections is reached"
                )
            self._lock.wait()

    # -- returning connections -----------------------------------------

    def _reset_connection(self, con):
        if not self._reset:
            return True
        try:
            con.rollback()
            return True
        except Exception:
            return False

    def _return_connection(self, wrapper):
        con = wrapper._steady
        with self._lock:
            if self._closed:
                self._discard_connection(con)
                self._lock.notify_all()
                return

            usable = self._connection_is_usable(con)
            if usable:
                usable = self._reset_connection(con)
            if not usable:
                self._discard_connection(con)
            elif self._maxcached and len(self._idle_cache) >= self._maxcached:
                self._discard_connection(con)
            else:
                self._idle_cache.append(con)
            self._lock.notify_all()

    def _return_shared_connection(self, wrapper, shared):
        con = shared.con
        with self._lock:
            if shared.shared > 0:
                shared.shared -= 1
            if self._closed or not self._connection_is_usable(con):
                self._discard_connection(con, shared)
            elif not self._reset_connection(con):
                self._discard_connection(con, shared)
            self._lock.notify_all()

    # -- cache management and shutdown ---------------------------------

    @property
    def cache(self):
        """The number of currently cached idle connections."""
        return len(self._idle_cache)

    @cache.setter
    def cache(self, value):
        if not isinstance(value, int):
            raise TypeError("cache must be an integer")
        if value < 0:
            raise ValueError("cache must not be negative")
        with self._lock:
            while len(self._idle_cache) > value:
                con = self._idle_cache.pop()
                self._discard_connection(con)
            while len(self._idle_cache) < value:
                if (
                    self._maxcached
                    and len(self._idle_cache) >= self._maxcached
                ):
                    break
                if (
                    self._maxconnections
                    and self._connections >= self._maxconnections
                ):
                    break
                con = self._create_connection()
                self._idle_cache.append(con)
                self._connections += 1
            self._lock.notify_all()

    def close(self):
        """Close all connections in the pool."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            idle = self._idle_cache
            self._idle_cache = []
            for con in idle:
                self._discard_connection(con)
            shared = list(self._shared_cache.values())
            self._shared_cache = {}
            for item in shared:
                self._discard_connection(item.con, item)
            self._connections = 0
            self._lock.notify_all()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def __repr__(self):
        return "<PooledDB connections=%d idle=%d shared=%d>" % (
            self._connections,
            len(self._idle_cache),
            len(self._shared_cache),
        )
