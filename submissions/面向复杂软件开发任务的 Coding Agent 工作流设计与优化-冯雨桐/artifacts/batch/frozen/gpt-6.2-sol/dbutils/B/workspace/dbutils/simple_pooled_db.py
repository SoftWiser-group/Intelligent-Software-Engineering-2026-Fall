"""A lightweight DB-API pool that preserves driver state on return."""

from threading import Lock

from .pooled_db import NotSupportedError
from .steady_db import _close_quietly, _threadsafety


class PooledDB:
    """Cache at most ``maxconnections`` idle connections, lazily opened.

    This pool leaves transactions and cursors untouched. The cache size does
    not limit the number of simultaneous checkouts.
    """

    def __init__(self, dbapi, maxconnections, *args, **kwargs):
        if _threadsafety(dbapi) == 0:
            raise NotSupportedError('Database module is not thread-safe')
        if maxconnections < 0:
            raise ValueError('maxconnections must be non-negative')
        self._creator = dbapi if callable(dbapi) else dbapi.connect
        self._args = args
        self._kwargs = kwargs
        self._maxconnections = maxconnections
        self._cache = []
        self._lock = Lock()

    def connection(self):
        """Borrow a connection until its proxy is closed."""
        with self._lock:
            con = self._cache.pop() if self._cache else None
        if con is None:
            con = self._creator(*self._args, **self._kwargs)
        return PooledDBConnection(self, con)

    def getConnection(self):  # noqa: N802
        """Compatibility alias for :meth:`connection`."""
        return self.connection()

    def cache(self, con):
        """Return a connection or close it if the idle cache is full."""
        with self._lock:
            if not self._maxconnections or len(self._cache) < self._maxconnections:
                self._cache.append(con)
                return
        _close_quietly(con)

    def close(self):
        """Close all currently idle connections."""
        with self._lock:
            idle, self._cache = self._cache, []
        for con in idle:
            _close_quietly(con)

    def __del__(self):
        if '_lock' in self.__dict__:
            self.close()


class PooledDBConnection:
    """Transparent lease of a raw DB-API connection."""

    def __init__(self, pool, con):
        self._pool = pool
        self._con = con
        self._lock = Lock()

    def close(self):
        with self._lock:
            con, self._con = self._con, None
        if con is not None:
            self._pool.cache(con)

    def __getattr__(self, name):
        con = self._con
        if con is None or name.startswith('_'):
            raise AttributeError(name)
        return getattr(con, name)

    def __setattr__(self, name, value):
        if name.startswith('_'):
            object.__setattr__(self, name, value)
        elif self._con is None:
            raise AttributeError(name)
        else:
            setattr(self._con, name, value)

    def __enter__(self):
        if self._con is None:
            raise AttributeError('Connection has been returned to the pool')
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        if '_lock' in self.__dict__:
            self.close()


SimplePooledDB = PooledDB
