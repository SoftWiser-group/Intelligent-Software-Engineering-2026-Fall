"""SimplePooledDB - a very simple DB-API 2 database connection pool.

Implements a simple pool of DB-API 2 connections with a completely
transparent interface: connections are taken from a fixed-size cache
and automatically returned to the pool when they are closed.

Usage::

    from dbutils.simple_pooled_db import PooledDB
    dbpool = PooledDB(pgdb, 5, host='localhost', database='mydb')
    db = dbpool.connection()
    cursor = db.cursor()
    cursor.execute('select ...')
    cursor.close()
    db.close()  # automatically return the connection to the pool

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

from queue import LifoQueue

__all__ = ['PooledDBError', 'NotSupportedError', 'PooledDB']


class PooledDBError(Exception):
    """General PooledDB error."""


class NotSupportedError(PooledDBError):
    """DB-API module not supported by PooledDB."""


class PooledDB:
    """A very simple DB-API 2 database connection pool.

    After you have created the connection pool, you can use
    connection() to get pooled DB-API 2 connections.  Closing a
    connection will return it to the pool instead of really closing it.
    """

    version = 'DBUtils 3.1.0'

    def __init__(self, dbapi, maxconnections, *args, **kwargs):
        """Set up the DB-API 2 connection pool.

        dbapi: the DB-API 2 compliant database module
        maxconnections: number of connections cached in the pool
        args, kwargs: the parameters that shall be passed to the
            connect function of the DB-API 2 module
        """
        try:
            threadsafety = dbapi.threadsafety
        except AttributeError:
            threadsafety = None
        if not threadsafety:
            raise NotSupportedError('Database module is not thread-safe.')
        self._dbapi = dbapi
        self._maxconnections = maxconnections
        self._args = args
        self._kwargs = kwargs
        # LIFO so that the most recently returned (warm) connection
        # is handed out again first
        self._queue = LifoQueue(maxconnections)
        self._connections = 0
        # fill the pool with the initial connections
        for _i in range(maxconnections):
            self._queue.put(self._create())

    def _create(self):
        """Create a new underlying connection."""
        con = self._dbapi.connect(*self._args, **self._kwargs)
        self._connections += 1
        return con

    def connection(self):
        """Get a connection from the pool.

        If no idle connection is available, this blocks until one
        is returned to the pool by another thread.
        """
        return PooledDBConnection(self)

    def getConnection(self):
        """Alias for connection()."""
        return self.connection()

    def _get_connection(self):
        """Get an idle underlying connection (blocking)."""
        return self._queue.get()

    def _return_connection(self, con):
        """Return an underlying connection to the pool."""
        self._queue.put(con)


class PooledDBConnection:
    """A transparent proxy for a pooled DB-API 2 connection.

    All attributes and methods are delegated to the underlying
    connection, except for close() which returns it to the pool.
    """

    def __init__(self, pool):
        """Get an idle connection from the pool and wrap it."""
        self._pool = pool
        self._con = pool._get_connection()

    def close(self):
        """Return the connection to the pool instead of closing it."""
        con = self.__dict__.get('_con')
        if con is not None:
            self._pool._return_connection(con)
            self._con = None

    def __getattr__(self, name):
        """Delegate all attributes to the underlying connection."""
        con = self.__dict__.get('_con')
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
