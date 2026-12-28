"""One steady DB-API connection per calling thread."""

from threading import local

from .steady_db import _driver, connect


class PersistentDBError(Exception):
    """Error managing persistent connections."""


class NotSupportedError(PersistentDBError):
    """The driver cannot be used by multiple threads."""


class PersistentDB:
    def __init__(self, creator, maxusage=None, setsession=None, failures=None,
                 ping=1, closeable=False, threadlocal=None, *args, **kwargs):
        if getattr(_driver(creator), 'threadsafety', 1) == 0:
            raise NotSupportedError('Database module is not thread-safe')
        self._options = (creator, maxusage, tuple(setsession or ()), failures, closeable) + args
        self._kwargs = dict(kwargs, ping=ping)
        self.thread = (threadlocal or local)()

    _connect = staticmethod(connect)

    def steady_connection(self):
        return self._connect(*self._options, **self._kwargs)

    def connection(self, shareable=False):
        con = getattr(self.thread, 'connection', None)
        if con is None:
            con = self.thread.connection = self.steady_connection()
        else:
            con._ping_check(1)
        return con

    def dedicated_connection(self):
        return self.connection(False)
