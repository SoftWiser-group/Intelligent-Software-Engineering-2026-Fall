"""A bounded pool that preserves the driver's connection state between leases."""

from threading import Condition

from .pooled_db import InvalidConnectionError, NotSupportedError
from .steady_db import _Proxy, _discard


class PooledDB:
    def __init__(self, dbapi, maxconnections, *args, **kwargs):
        if getattr(dbapi, 'threadsafety', 1) == 0:
            raise NotSupportedError('Database module is not thread-safe')
        if maxconnections < 0:
            raise ValueError('maxconnections must be nonnegative')
        self._factory = getattr(dbapi, 'connect', dbapi)
        self._args, self._kwargs = args, kwargs
        self._maxconnections = maxconnections
        self._free = []
        self._count = 0
        self._closed = False
        self._lock = Condition()

    def connection(self):
        with self._lock:
            while not self._closed:
                if self._free:
                    con = self._free.pop()
                elif not self._maxconnections or self._count < self._maxconnections:
                    con = self._factory(*self._args, **self._kwargs)
                    self._count += 1
                else:
                    self._lock.wait()
                    continue
                return PooledDBConnection(self, con)
            raise InvalidConnectionError('Pool is closed')

    getConnection = connection

    def close(self):
        with self._lock:
            self._closed = True
            while self._free:
                _discard(self._free.pop())
                self._count -= 1
            self._lock.notify_all()


class PooledDBConnection(_Proxy):
    def __init__(self, pool, con):
        self._pool, self._con = pool, con

    def _target(self):
        return self._con

    def close(self):
        pool = self._pool
        with pool._lock:
            con, self._con = self._con, None
            if con is None:
                return
            if pool._closed:
                _discard(con)
                pool._count -= 1
            else:
                pool._free.append(con)
            pool._lock.notify()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        self.close()


SimplePooledDB = PooledDB
