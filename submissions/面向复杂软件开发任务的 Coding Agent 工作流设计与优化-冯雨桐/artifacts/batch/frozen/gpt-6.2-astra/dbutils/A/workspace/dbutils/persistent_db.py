"""Thread-affine connections backed by the steady DB-API wrapper."""
from threading import local

from ._common import driver_info
from .steady_db import connect


class PersistentDBError(Exception):
    """Base error for persistent connection management."""


class NotSupportedError(PersistentDBError):
    """The driver cannot be used from multiple threads."""


class PersistentDB:
    def __init__(self, creator, maxusage=None, setsession=None, failures=None,
                 ping=1, closeable=False, threadlocal=None, *args, **kwargs):
        if not driver_info(creator)[2]:
            raise NotSupportedError('Database module is not thread-safe')
        self._creator = creator
        self._options = (maxusage, tuple(setsession or ()), failures, ping, closeable)
        self._args, self._kwargs = args, kwargs
        self.thread = (threadlocal or local)()

    def steady_connection(self):
        usage, sql, failures, ping, closeable = self._options
        return connect(self._creator, usage, sql, failures, closeable,
                       *self._args, ping=ping, **self._kwargs)

    def connection(self, shareable=False):
        con = getattr(self.thread, 'connection', None)
        if con is None:
            con = self.thread.connection = self.steady_connection()
        else:
            con._ping_check(1)
        return con

    def dedicated_connection(self):
        return self.connection(False)
