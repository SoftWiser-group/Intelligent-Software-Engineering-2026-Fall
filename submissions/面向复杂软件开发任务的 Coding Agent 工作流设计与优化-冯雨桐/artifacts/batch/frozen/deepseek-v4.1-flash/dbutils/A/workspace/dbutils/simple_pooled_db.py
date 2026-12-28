"""A very simple, transparent DB-API 2 connection pool.

Connections are handed to the caller as proxy objects.  Calling
``close()`` on a proxy immediately returns the raw connection to the
pool.  This module is intentionally small; :mod:`dbutils.pooled_db`
provides the full-featured pool.
"""

from threading import Lock

__all__ = ["PooledDB", "PooledDBConnection"]


class PooledDBConnection:
    """Transparent proxy for a raw DB-API 2 connection."""

    def __init__(self, pool, con):
        self._pool = pool
        self._con = con

    def close(self):
        """Return the underlying connection to the pool."""
        con = self.__dict__.get("_con")
        if con is None:
            return
        self._con = None
        self._pool.cache(con)

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        con = self.__dict__.get("_con")
        if con is None:
            raise AttributeError(name)
        return getattr(con, name)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def __del__(self):
        try:
            if self.__dict__.get("_con") is not None:
                self.close()
        except Exception:
            pass

    def __repr__(self):
        con = self.__dict__.get("_con")
        if con is None:
            return "<PooledDBConnection returned>"
        return "<PooledDBConnection %r>" % (con,)


class PooledDB:
    """A lightweight pool of DB-API 2 connections."""

    def __init__(self, dbapi, maxconnections, *args, **kwargs):
        if not isinstance(maxconnections, int):
            raise TypeError("maxconnections must be an integer")
        if maxconnections < 0:
            raise ValueError("maxconnections must not be negative")
        self.dbapi = dbapi
        self.maxconnections = maxconnections
        self._args = args
        self._kwargs = kwargs
        self._connections = []
        self._lock = Lock()

    @property
    def connections(self):
        """Return a snapshot of the cached raw connections."""
        with self._lock:
            return list(self._connections)

    def _create_connection(self):
        connect_method = getattr(self.dbapi, "connect", None)
        if callable(connect_method):
            return connect_method(*self._args, **self._kwargs)
        if callable(self.dbapi):
            return self.dbapi(*self._args, **self._kwargs)
        raise TypeError(
            "dbapi must be a DB-API 2 module or a connection factory"
        )

    def connection(self):
        """Get a connection from the pool."""
        with self._lock:
            if self._connections:
                con = self._connections.pop()
            else:
                con = None
        if con is None:
            con = self._create_connection()
        return PooledDBConnection(self, con)

    def getConnection(self):
        """Alias for :meth:`connection` (legacy Webware API)."""
        return self.connection()

    def cache(self, con):
        """Return a raw connection to the pool."""
        if con is None:
            return
        with self._lock:
            if not self.maxconnections or len(self._connections) < self.maxconnections:
                self._connections.append(con)
                return
        try:
            con.close()
        except Exception:
            pass

    def close(self):
        """Close all cached connections."""
        with self._lock:
            connections = self._connections
            self._connections = []
        for con in connections:
            try:
                con.close()
            except Exception:
                pass

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def __repr__(self):
        return "<SimplePooledDB maxconnections=%d cached=%d>" % (
            self.maxconnections,
            len(self._connections),
        )
