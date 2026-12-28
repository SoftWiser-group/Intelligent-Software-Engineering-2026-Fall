"""SimplePooledPg - a very simple classic PyGreSQL connection pool.

Implements a pool of threadsafe cached connections to a PostgreSQL
database which are transparently reused, using the classic PyGreSQL
API. This is a simplified version of PooledPg without failover, usage
limits or session preparation.

Usage::

    from dbutils.simple_pooled_pg import PooledPg

    dbpool = PooledPg(5, host='localhost', dbname='mydb')
    db = dbpool.connection()
    db.query('select * from users')
    db.close()  # returns the connection to the pool

Classic PyGreSQL connections are not shared between threads, so the
pool hands them out from a synchronized queue and blocks when it is
exhausted.
"""

from queue import Queue

from . import __version__
from .steady_pg import _pg_connection_class

__all__ = ['PooledPg', 'PooledPgConnection']


class PooledPgConnection:
    """A proxy class for pooled PostgreSQL connections.

    You don't normally deal with this class directly,
    but use PooledPg to get new connections.
    """

    def __init__(self, pool, con):
        """Create a pooled PostgreSQL connection."""
        self._con = con
        self._pool = pool

    def close(self):
        """Close the pooled connection."""
        # Instead of actually closing the connection,
        # return it to the pool so that it can be reused.
        if self._con is not None:
            self._pool.cache(self._con)
            self._con = None

    def __getattr__(self, name):
        """Get the attribute with the given name."""
        # All other attributes are the same.
        return getattr(self._con, name)

    def __del__(self):
        """Delete the pooled connection."""
        self.close()


class PooledPg:
    """A very simple PostgreSQL connection pool.

    After you have created the connection pool,
    you can get connections using getConnection().
    """

    version = __version__

    def __init__(self, maxconnections, *args, **kwargs):
        """Set up the PostgreSQL connection pool.

        maxconnections: the number of connections cached in the pool
        args, kwargs: the parameters that shall be used to establish
            the PostgreSQL connections using pg.connect()
        """
        db = _pg_connection_class()
        # Since there is no connection level safety, we
        # build the pool using the synchronized queue class
        # that implements all the required locking semantics.
        self._queue = Queue(maxconnections)
        # Establish all database connections (it would be better to
        # only establish a part of them now, and the rest on demand).
        for _i in range(maxconnections):
            self.cache(db(*args, **kwargs))

    def cache(self, con):
        """Add or return a connection to the pool."""
        self._queue.put(con)

    def connection(self):
        """Get a connection from the pool."""
        return PooledPgConnection(self, self._queue.get())

    def getConnection(self):  # noqa: N802
        """Get a connection from the pool (alias for connection())."""
        return self.connection()
