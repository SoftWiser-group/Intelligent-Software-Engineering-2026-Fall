"""SimplePooledPg - a very simple classic PyGreSQL connection pool.

Implements a simple pool of classic PyGreSQL (pg) connections with a
completely transparent interface: connections are automatically
returned to the pool when they are closed.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

import threading

__all__ = ['PooledPg', 'PooledPgConnection']


class PooledPg:
    """A very simple classic PyGreSQL database connection pool.

    After you have created the connection pool, you can use
    connection() to get pooled, thread-safe PyGreSQL connections.
    """

    version = '3.1.0'

    def __init__(self, maxconnections=0, *args, **kwargs):
        """Set up the classic PyGreSQL connection pool.

        maxconnections: the number of connections cached in the pool
            (the default of 0 means an unlimited number of connections)
        args, kwargs: the parameters passed to the pg.DB constructor
        """
        import pg
        self._pg = pg
        self._maxconnections = maxconnections
        self._args, self._kwargs = args, kwargs
        self._condition = threading.Condition()
        # LIFO idle cache so leftover connection state is inherited
        self._idle_cache = []
        for _i in range(maxconnections):
            self._idle_cache.append(pg.DB(*args, **kwargs))

    def connection(self):
        """Get a classic PyGreSQL connection from the pool."""
        with self._condition:
            while self._maxconnections and not self._idle_cache:
                self._condition.wait()
            try:
                con = self._idle_cache.pop()
            except IndexError:
                con = self._pg.DB(*self._args, **self._kwargs)
        return PooledPgConnection(self, con)

    def getConnection(self):
        """Alias for connection() (backward compatibility)."""
        return self.connection()

    def cache(self, con):
        """Put a PyGreSQL connection back into the pool."""
        with self._condition:
            self._idle_cache.append(con)
            self._condition.notify()


class PooledPgConnection:
    """Auxiliary proxy class for pooled connections.

    All methods are transparently delegated to the underlying PyGreSQL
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
