"""SimplePooledPg - a very simple classic PyGreSQL connection pool.

Implements a simple pool of PostgreSQL connections with a completely
transparent interface, based on the DB-API 2 compliant PyGreSQL
interface (the pgdb module).

Usage::

    from dbutils.simple_pooled_pg import PooledPg
    dbpool = PooledPg(5, dbname='mydb')
    db = dbpool.connection()
    cursor = db.cursor()
    cursor.execute('select ...')
    cursor.close()
    db.close()  # automatically return the connection to the pool

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

from .simple_pooled_db import PooledDB as SimplePooledDB

__all__ = ['PooledPgError', 'NotSupportedError', 'PooledPg']


class PooledPgError(Exception):
    """General PooledPg error."""


class NotSupportedError(PooledPgError):
    """DB-API module not supported by PooledPg."""


class PooledPg:
    """A very simple classic PyGreSQL connection pool.

    After you have created the connection pool, you can use
    connection() to get pooled PostgreSQL connections.  Closing a
    connection will return it to the pool instead of really closing it.
    """

    version = 'DBUtils 3.1.0'

    def __init__(self, maxconnections, *args, **kwargs):
        """Set up the PostgreSQL connection pool.

        maxconnections: number of connections cached in the pool
        args, kwargs: parameters passed to the pgdb connect function
        """
        # import lazily so that the module can be imported without PyGreSQL
        import pgdb

        self._pool = SimplePooledDB(pgdb, maxconnections, *args, **kwargs)

    def connection(self):
        """Get a connection from the pool."""
        return self._pool.connection()

    def getConnection(self):
        """Alias for connection()."""
        return self._pool.getConnection()
