"""SimplePooledDB - a very simple DB-API 2 database connection pool.

Implements a simple pool of DB-API 2 connections with a completely
transparent interface: connections are automatically returned to the
pool when they are closed.  Suitable for simple connection pooling
requirements where the advanced features of PooledDB are not needed.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

import threading

__all__ = ['PooledDB', 'PooledDBConnection']


class PooledDB:
    """A very simple DB-API 2 database connection pool.

    After you have created the connection pool, you can use
    connection() to get pooled, thread-safe DB-API 2 connections.
    """

    version = '3.1.0'

    def __init__(self, dbapi, maxconnections=0, *args, **kwargs):
        """Set up the DB-API 2 connection pool.

        dbapi: the DB-API 2 compliant database interface module
        maxconnections: the number of connections cached in the pool
            (the default of 0 means an unlimited number of connections)
        args, kwargs: the parameters that shall be passed to the
            connection constructor of the DB-API 2 module
        """
        self._dbapi = dbapi
        self._maxconnections = maxconnections
        self._args, self._kwargs = args, kwargs
        self._condition = threading.Condition()
        # LIFO idle cache: the most recently returned connection is
        # reused first, so leftover state (e.g. open cursors) is
        # inherited by the next user of the pool
        self._idle_cache = []
        # establish the initial pool of connections
        for _i in range(maxconnections):
            self._idle_cache.append(self._dbapi.connect(*args, **kwargs))

    def connection(self):
        """Get a DB-API 2 connection from the pool.

        If the pool is exhausted and the maximum number of connections
        has been reached, this will block until a connection is returned.
        """
        with self._condition:
            while self._maxconnections and not self._idle_cache:
                self._condition.wait()
            try:
                con = self._idle_cache.pop()
            except IndexError:
                con = self._dbapi.connect(*self._args, **self._kwargs)
        return PooledDBConnection(self, con)

    def getConnection(self):
        """Alias for connection() (backward compatibility)."""
        return self.connection()

    def cache(self, con):
        """Put a DB-API 2 connection back into the pool."""
        with self._condition:
            self._idle_cache.append(con)
            self._condition.notify()


class PooledDBConnection:
    """Auxiliary proxy class for pooled connections.

    All methods are transparently delegated to the underlying DB-API 2
    connection; closing the connection returns it to the pool.
    """

    def __init__(self, pool, con):
        """Create a pooled connection wrapper."""
        self._pool = pool
        self._con = con

    def close(self):
        """Close the pooled connection (return it to the pool)."""
        if self._con is not None:
            self._pool.cache(self._con)
            self._con = None

    def __getattr__(self, name):
        """Delegate all methods to the underlying connection."""
        con = self.__dict__.get('_con')
        if con is None:
            raise AttributeError(name)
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
