"""Thread-affine steady connections for DB-API drivers."""

from threading import local

from .steady_db import _threadsafety, connect


class PersistentDBError(Exception):
    """Base error for persistent connection managers."""


class NotSupportedError(PersistentDBError):
    """The driver does not support use in a multi-threaded process."""


class PersistentDB:
    """Keep one steady connection per thread for each manager instance."""

    def __init__(self, creator, maxusage=None, setsession=None, failures=None,
                 ping=1, closeable=False, threadlocal=None, *args, **kwargs):
        if _threadsafety(creator) == 0:
            raise NotSupportedError('Database module is not thread-safe')
        self._creator = creator
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._failures = failures
        self._ping = ping
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        self.thread = (threadlocal or local)()

    def steady_connection(self):
        """Create an independent steady connection without caching it."""
        return connect(
            self._creator, self._maxusage, self._setsession, self._failures,
            self._ping, self._closeable, *self._args, **self._kwargs
        )

    def connection(self, shareable=False):
        """Return this thread's persistent connection."""
        con = getattr(self.thread, 'connection', None)
        if con is None:
            con = self.steady_connection()
            self.thread.connection = con
        else:
            con._ping_check(1)
        return con

    def dedicated_connection(self):
        """Return this thread's persistent connection."""
        return self.connection(False)
