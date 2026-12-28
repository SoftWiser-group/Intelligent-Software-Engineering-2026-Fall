"""A bounded, blocking pool with transparent, unreset driver connections."""
from threading import Condition

from ._common import ForwardAttributes, discard, driver_info, limit
from .pooled_db import InvalidConnectionError, NotSupportedError


class PooledDBConnection(ForwardAttributes):
    def __init__(self, pool, con):
        self._pool = pool
        self._con = con

    def _target(self):
        if self._con is None:
            raise AttributeError('Connection has been returned')
        return self._con

    def close(self):
        with self._pool._lock:
            if self._con is not None:
                con, self._con = self._con, None
                self._pool._return(con)

    def __enter__(self):
        self._target()
        return self

    def __exit__(self, *exc_info):
        self.close()

    def __del__(self):
        if getattr(self, '_con', None) is not None:
            self.close()


class PooledDB:
    _lease_class = PooledDBConnection

    def __init__(self, dbapi, maxconnections, *args, **kwargs):
        self._factory, _, level = driver_info(dbapi)
        if not level:
            raise NotSupportedError('Database module is not thread-safe')
        self._limit = limit(maxconnections, 'maxconnections')
        self._args, self._kwargs = args, kwargs
        self._idle = []
        self._size = 0
        self._lock = Condition()
        self._closed = False

    def connection(self):
        with self._lock:
            while not self._closed:
                if self._idle:
                    con = self._idle.pop()
                elif not self._limit or self._size < self._limit:
                    con = self._factory(*self._args, **self._kwargs)
                    self._size += 1
                else:
                    self._lock.wait()
                    continue
                return self._lease_class(self, con)
            raise InvalidConnectionError('Pool has been closed')

    getConnection = connection

    def _return(self, con):
        if self._closed:
            discard(con)
            self._size -= 1
        else:
            self._idle.append(con)
        self._lock.notify()

    def close(self):
        with self._lock:
            self._closed = True
            while self._idle:
                discard(self._idle.pop())
                self._size -= 1
            self._lock.notify_all()


SimplePooledDB = PooledDB
