"""A lightweight, bounded idle cache for DB-API 2 connections."""

from threading import Lock

from ._common import ConnectionProxy, close_quietly, driver_threadsafety
from .pooled_db import NotSupportedError


class PooledDB:
    """Cache up to maxconnections idle connections, opening extras as needed."""

    def __init__(self, dbapi, maxconnections, *args, **kwargs):
        if driver_threadsafety(dbapi) == 0:
            raise NotSupportedError('Database module is not thread-safe')
        self._connect = getattr(dbapi, 'connect', dbapi)
        self._args, self._kwargs = args, kwargs
        self._maxconnections = max(0, maxconnections or 0)
        self._cache = []
        self._lock = Lock()
        self._generation = 0
        try:
            for _ in range(self._maxconnections):
                self._cache.append(self._new_connection())
        except BaseException:
            self.close()
            raise

    def _new_connection(self):
        return self._connect(*self._args, **self._kwargs)

    def connection(self):
        """Borrow a driver connection from the idle cache."""
        with self._lock:
            con = self._cache.pop() if self._cache else None
            generation = self._generation
        if con is None:
            con = self._new_connection()
        return PooledDBConnection(self, con, generation)

    getConnection = connection

    def cache(self, con, generation=None):
        """Return a connection to the idle cache, closing it if the cache is full."""
        with self._lock:
            if (generation is None or generation == self._generation) and (
                    not self._maxconnections or len(self._cache) < self._maxconnections):
                self._cache.append(con)
                return
        close_quietly(con)

    def close(self):
        with self._lock:
            self._generation += 1
            connections, self._cache = self._cache, []
        for con in connections:
            close_quietly(con)

    def __del__(self):
        if hasattr(self, '_lock'):
            self.close()


class PooledDBConnection(ConnectionProxy):
    """Forward driver calls until the lease is closed."""

    def __init__(self, pool, con, generation=None):
        self._pool, self._con = pool, con
        self._generation = generation

    def _connection(self):
        if self._con is None:
            raise AttributeError('Connection has been returned to the pool')
        return self._con

    def close(self):
        if self._con is not None:
            con, self._con = self._con, None
            self._pool.cache(con, self._generation)

    def __enter__(self):
        self._connection()
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        self.close()


SimplePooledDB = PooledDB
