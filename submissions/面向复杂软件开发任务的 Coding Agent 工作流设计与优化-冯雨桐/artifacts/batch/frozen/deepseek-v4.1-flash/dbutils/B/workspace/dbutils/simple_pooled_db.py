"""SimplePooledDB - a lightweight DB-API 2 connection pool.

This is a deliberately simple pool.  Connections are handed out as wrappers
whose ``close`` method returns the underlying connection to the pool.  There
is no connection reset and no automatic reopening; use
:class:`dbutils.pooled_db.PooledDB` when those features are required.
"""

import threading

from .pooled_db import TooManyConnectionsError

__all__ = ["PooledDB"]


class PooledDBCursor:
    """A cursor that keeps track of the number of open cursors."""

    ver = 0

    def __init__(self, con, cursor):
        self._con = con
        self._cursor = cursor
        self._closed = False

    def close(self):
        if not self._closed:
            self._closed = True
            try:
                self._cursor.close()
            except Exception:
                pass
            self._con._cursor_closed()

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


class PooledDBConnection:
    """A connection checked out from a simple pool."""

    ver = 0

    def __init__(self, pool, con, open_cursors=0):
        self._pool = pool
        self._con = con
        self._closed = False
        self.open_cursors = open_cursors
        try:
            con._dbutils_open_cursors = open_cursors
        except Exception:
            pass

    def cursor(self, *args, **kwargs):
        cursor = self._con.cursor(*args, **kwargs)
        self.open_cursors += 1
        try:
            self._con._dbutils_open_cursors = self.open_cursors
        except Exception:
            pass
        return PooledDBCursor(self, cursor)

    def _cursor_closed(self):
        if not self._closed:
            if self.open_cursors > 0:
                self.open_cursors -= 1
            try:
                self._con._dbutils_open_cursors = self.open_cursors
            except Exception:
                pass

    def close(self):
        """Return the connection to the pool."""
        if self._closed:
            return
        con = self._con
        count = self.open_cursors
        self._closed = True
        try:
            con._dbutils_open_cursors = count
        except Exception:
            pass
        # After returning the connection the wrapper no longer exposes the
        # cursor counter; a new wrapper restores it on the next checkout.
        try:
            del self.open_cursors
        except AttributeError:
            pass
        self._con = None
        self._pool._return_connection(con)

    def __getattr__(self, name):
        if name.startswith("_") or name == "open_cursors":
            raise AttributeError(name)
        con = object.__getattribute__(self, "_con")
        if con is None:
            raise AttributeError(name)
        return getattr(con, name)

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))


class PooledDB:
    """A simple, thread-safe connection pool."""

    ver = 0

    def __init__(self, dbapi, maxconnections, *args, **kwargs):
        """Create a pool for connections created by *dbapi*."""
        if getattr(dbapi, "threadsafety", 1) < 1:
            from .pooled_db import NotSupportedError

            raise NotSupportedError("Database module is not thread-safe")
        self._dbapi = dbapi
        self._maxconnections = max(int(maxconnections or 0), 0)
        self._args = args
        self._kwargs = kwargs
        self._pool = []
        self._connections = 0
        self._lock = threading.Condition()

    def _new_connection(self):
        return self._dbapi.connect(*self._args, **self._kwargs)

    def connection(self):
        """Get a connection from the pool."""
        with self._lock:
            if self._pool:
                con = self._pool.pop(0)
                open_cursors = getattr(con, "_dbutils_open_cursors", 0)
                return PooledDBConnection(self, con, open_cursors)
            if self._maxconnections and self._connections >= self._maxconnections:
                raise TooManyConnectionsError("Too many connections")
            con = self._new_connection()
            self._connections += 1
            return PooledDBConnection(self, con, 0)

    getConnection = connection

    def _return_connection(self, con):
        with self._lock:
            self._pool.append(con)
            self._lock.notify_all()

    def close(self):
        """Close all idle connections in the pool."""
        with self._lock:
            for con in self._pool:
                try:
                    con.close()
                except Exception:
                    pass
                if self._connections > 0:
                    self._connections -= 1
            self._pool[:] = []
            self._lock.notify_all()

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))
