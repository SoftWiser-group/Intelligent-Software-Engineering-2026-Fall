"""PooledPg - pool of steady classic PyGreSQL connections.

Implements a pool of steady, thread-safe connections to PostgreSQL
using the DB-API 2 compliant PyGreSQL interface (the pgdb module).

Usage::

    from dbutils.pooled_pg import PooledPg
    pool = PooledPg(5, dbname='mydb')
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute('select ...')
    cursor.close()
    db.close()  # return the connection to the pool

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

from .pooled_db import InvalidConnectionError as DBInvalidConnectionError
from .pooled_db import NotSupportedError as DBNotSupportedError
from .pooled_db import PooledDB
from .pooled_db import TooManyConnectionsError as DBTooManyConnectionsError

__all__ = [
    'PooledPgError',
    'NotSupportedError',
    'InvalidConnectionError',
    'TooManyConnectionsError',
    'PooledPg',
]


class PooledPgError(Exception):
    """General PooledPg error."""


class NotSupportedError(PooledPgError, DBNotSupportedError):
    """DB-API module not supported by PooledPg."""


class InvalidConnectionError(PooledPgError, DBInvalidConnectionError):
    """Tried to use an invalid (already closed) pooled connection."""


class TooManyConnectionsError(PooledPgError, DBTooManyConnectionsError):
    """Tried to exceed the maximum number of connections."""


class PooledPg:
    """Pool for threadsafe classic PyGreSQL connections.

    After you have created the connection pool, you can use
    connection() to get pooled, steady PostgreSQL connections.
    """

    version = 'DBUtils 3.1.0'

    def __init__(
        self,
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
        """Set up the PostgreSQL connection pool.

        mincached: initial number of idle connections in the pool
        maxcached: maximum number of idle connections in the pool
        maxshared: maximum number of shared connections allowed
        maxconnections: maximum number of connections generally allowed
        blocking: block and wait when exceeding the maximum
        maxusage: maximum number of reuses of a single connection
        setsession: optional list of SQL commands for session preparation
        reset: how connections should be reset when returned to the pool
        failures: optional exception class(es) triggering the failover
        ping: determines when the connection should be checked
        args, kwargs: parameters passed to the pgdb connect function
        """
        # import lazily so that the module can be imported without PyGreSQL
        from pgdb import connect

        self._pool = PooledDB(
            connect,
            mincached,
            maxcached,
            maxshared,
            maxconnections,
            blocking,
            maxusage,
            setsession,
            reset,
            failures,
            ping,
            *args,
            **kwargs,
        )

    def steady_connection(self):
        """Get a steady, unpooled PostgreSQL connection."""
        return self._pool.steady_connection()

    def connection(self, shareable=True):
        """Get a steady, cached PostgreSQL connection from the pool."""
        try:
            return self._pool.connection(shareable)
        except DBTooManyConnectionsError:
            raise TooManyConnectionsError(
                'Too many connections are already open.') from None

    def dedicated_connection(self):
        """Alias for connection(shareable=False)."""
        return self.connection(shareable=False)

    def cache(self, con):
        """Put a dedicated connection back into the idle cache."""
        self._pool.cache(con)

    def unshare(self, con):
        """Decrease the share count of a shared connection."""
        self._pool.unshare(con)

    def close(self):
        """Close all idle connections in the pool."""
        self._pool.close()
