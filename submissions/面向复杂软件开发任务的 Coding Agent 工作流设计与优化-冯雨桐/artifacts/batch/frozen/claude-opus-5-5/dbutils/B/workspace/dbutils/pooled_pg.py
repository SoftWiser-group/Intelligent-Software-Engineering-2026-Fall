"""PooledPg - pooling for classic PyGreSQL connections.

Implements a pool of steady, thread-safe cached connections to a
PostgreSQL database which are transparently reused, using the classic
(not DB-API 2 compliant) PyGreSQL API.

Usage::

    from dbutils.pooled_pg import PooledPg

    pool = PooledPg(5, dbname='mydb')
    db = pool.connection()
    db.query('select * from users')
    db.close()  # returns the connection to the pool

Classic PyGreSQL connections are not thread-safe on the connection
level, so connections are never shared; maxshared only serves as a lower
bound for maxconnections, for compatibility with PooledDB.
"""

from contextlib import suppress
from threading import Condition

from . import __version__
from .steady_pg import SteadyPgConnection

__all__ = [
    'PooledPg', 'PooledPgConnection', 'PooledPgError',
    'InvalidConnectionError', 'TooManyConnectionsError',
]


class PooledPgError(Exception):
    """General PooledPg error."""


class InvalidConnectionError(PooledPgError):
    """Database connection is invalid."""


class TooManyConnectionsError(PooledPgError):
    """Too many database connections were opened."""


# deprecated alias names for error classes
InvalidConnection = InvalidConnectionError
TooManyConnections = TooManyConnectionsError


class PooledPg:
    """Pool for classic PyGreSQL connections.

    After you have created the connection pool, you can use
    connection() to get pooled, steady PostgreSQL connections.
    """

    version = __version__

    def __init__(
            self, mincached=0, maxcached=0,
            maxshared=0, maxconnections=0, blocking=False,
            maxusage=None, setsession=None, reset=True,
            failures=None, ping=1,
            *args, **kwargs):
        """Set up the PostgreSQL connection pool.

        mincached: initial number of connections in the pool
            (0 means no connections are made at startup)
        maxcached: maximum number of connections in the pool
            (0 or None means unlimited pool size)
        maxshared: maximum number of shared connections allowed
            (classic PyGreSQL connections are never shared, so this
            only raises maxconnections to at least this value)
        maxconnections: maximum number of connections generally allowed
            (0 or None means an arbitrary number of connections)
        blocking: determines behavior when exceeding the maximum
            (if this is set to true, block and wait until the number of
            connections decreases, otherwise an error will be reported)
        maxusage: maximum number of reuses of a single connection
            (0 or None means unlimited reuse)
            When this maximum usage number of the connection is reached,
            the connection is automatically reset (closed and reopened).
        setsession: optional list of SQL commands that may serve to prepare
            the session, e.g. ["set datestyle to ...", "set time zone ..."]
        reset: how connections should be reset when returned to the pool
            (False or None to rollback transactions started with begin(),
            True to always issue a rollback, 2 for a complete reset)
        failures: accepted for compatibility with PooledDB; SteadyPg
            treats every error on a dead connection as a failure
        ping: 1 (default) checks the connection when it is fetched from
            the pool and resets it if it is dead, 0 disables this check
        args, kwargs: the parameters that shall be used to establish
            the PostgreSQL connections using class PyGreSQL pg.DB()
        """
        self._args, self._kwargs = args, kwargs
        self._maxusage = maxusage
        self._setsession = setsession
        self._reset = reset
        self._failures = failures
        self._ping = ping if isinstance(ping, int) else 0
        self._blocking = blocking
        mincached = mincached or 0
        maxcached = maxcached or 0
        maxshared = maxshared or 0
        maxconnections = maxconnections or 0
        if maxcached and maxcached < mincached:
            maxcached = mincached
        self._maxcached = maxcached
        self._maxshared = maxshared
        if maxconnections:
            maxconnections = max(maxconnections, maxcached, maxshared)
        self._maxconnections = maxconnections
        self._idle_cache = []  # the actual pool of idle connections
        self._lock = Condition()
        self._connections = 0
        # establish an initial number of idle database connections
        idle = [self.connection() for _ in range(mincached)]
        while idle:
            idle.pop().close()

    def steady_connection(self):
        """Get a steady, unpooled PostgreSQL connection."""
        return SteadyPgConnection(
            self._maxusage, self._setsession, True,
            *self._args, **self._kwargs)

    def connection(self):
        """Get a steady, cached PostgreSQL connection from the pool."""
        with self._lock:
            while (self._maxconnections
                    and self._connections >= self._maxconnections):
                self._wait_lock()
            try:  # first try to get it from the idle cache
                con = self._idle_cache.pop(0)
            except IndexError:  # else get a fresh connection
                con = self.steady_connection()
            else:
                if self._ping & 1:
                    con._ping_check()
            self._connections += 1
        return PooledPgConnection(self, con)

    def dedicated_connection(self):
        """Alias for connection(); pg connections are never shared."""
        return self.connection()

    def cache(self, con):
        """Put a connection back into the pool cache."""
        with self._lock:
            try:
                if self._reset == 2:
                    con.reset()  # reset the connection completely
                elif self._reset or con._transaction:
                    with suppress(Exception):
                        con.rollback()  # rollback a possible transaction
            except Exception:  # noqa: S110
                pass
            if not self._maxcached or len(self._idle_cache) < self._maxcached:
                self._idle_cache.append(con)
            else:  # the idle cache is already full
                con._close()  # so close the connection
            self._connections -= 1
            self._lock.notify()

    def close(self):
        """Close all connections in the pool."""
        with self._lock:
            while self._idle_cache:
                con = self._idle_cache.pop(0)
                with suppress(Exception):
                    con._close()
            self._lock.notify_all()

    def __del__(self):
        """Delete the pool."""
        try:  # noqa: SIM105
            self.close()
        except:  # noqa: E722, S110
            pass

    def _wait_lock(self):
        """Wait until notified or report an error."""
        if not self._blocking:
            raise TooManyConnectionsError
        self._lock.wait()


class PooledPgConnection:
    """Proxy class for pooled PostgreSQL connections."""

    def __init__(self, pool, con):
        """Create a pooled DB-API 2 connection.

        pool: the corresponding PooledPg instance
        con: the underlying SteadyPg connection
        """
        self._pool = pool
        self._con = con

    def close(self):
        """Close the pooled connection."""
        # Instead of actually closing the connection,
        # return it to the pool so that it can be reused.
        if self._con:
            self._pool.cache(self._con)
            self._con = None

    def reopen(self):
        """Reopen the pooled connection."""
        # If the connection is already back in the pool,
        # get another connection from the pool,
        # otherwise reopen the underlying connection.
        if self._con:
            self._con.reopen()
        else:
            self._con = self._pool.connection()._release()

    def _release(self):
        """Detach and return the steady connection (used by reopen)."""
        con, self._con = self._con, None
        return con

    def __getattr__(self, name):
        """Get the attribute with the given name."""
        # All other attributes are the same.
        if self.__dict__.get('_con'):
            return getattr(self._con, name)
        raise InvalidConnectionError

    def __del__(self):
        """Delete the pooled connection."""
        try:  # noqa: SIM105
            self.close()
        except:  # noqa: E722, S110
            pass

    def __enter__(self):
        """Enter a runtime context for the connection."""
        return self

    def __exit__(self, *exc):
        """Exit a runtime context for the connection."""
        self.close()
