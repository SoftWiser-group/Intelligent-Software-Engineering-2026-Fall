"""Thread-local, hardened DB-API 2 connections."""

from threading import local

from ._common import driver_threadsafety
from .steady_db import SteadyDBConnection


class PersistentDBError(Exception):
    """Base exception for persistent connections."""


class NotSupportedError(PersistentDBError):
    """The driver cannot be used in a multithreaded application."""


class PersistentDB:
    """Create and reuse one steady connection per thread."""

    def __init__(self, creator, maxusage=None, setsession=None, failures=None,
                 ping=1, closeable=False, threadlocal=None, *args, **kwargs):
        if driver_threadsafety(creator) == 0:
            raise NotSupportedError('Database module is not thread-safe')
        self._creator = creator
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._failures = failures
        self._ping = ping
        self._closeable = closeable
        self._args, self._kwargs = args, kwargs
        self.thread = (local if threadlocal is None else threadlocal)()

    def steady_connection(self):
        """Return a new steady connection outside the thread-local cache."""
        con = SteadyDBConnection(self._creator, self._maxusage, self._setsession,
                                 self._failures, self._ping, self._closeable,
                                 *self._args, **self._kwargs)
        if driver_threadsafety(self._creator, con._con) == 0:
            con._close()
            raise NotSupportedError('Database module is not thread-safe')
        return con

    def connection(self, shareable=False):
        """Return this thread's connection. The connection is always dedicated."""
        con = getattr(self.thread, 'connection', None)
        if con is None:
            con = self.thread.connection = self.steady_connection()
        else:
            con._ping_check()
        return con

    def dedicated_connection(self):
        return self.connection(False)

    def close(self):
        """Release the calling thread's cached connection."""
        con = getattr(self.thread, 'connection', None)
        if con is not None:
            del self.thread.connection
            con._close()
