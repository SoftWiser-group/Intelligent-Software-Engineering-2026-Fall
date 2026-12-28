"""SteadyDB - hardened DB-API 2 connections.

This module wraps a DB-API 2 connection so that it is reopened
transparently when it was closed, lost, or has been used too often.

Usage::

    from dbutils.steady_db import connect
    db = connect(creator, maxusage, setsession, failures, ping, closeable,
                 *args, **kwargs)

The returned object behaves like a normal DB-API 2 connection.
"""

import sys

__all__ = [
    'connect', 'SteadyDBConnection', 'SteadyDBCursor',
    'SteadyDBError', 'InvalidCursorError',
]

__version__ = '3.1.0'


class SteadyDBError(Exception):
    """General SteadyDB error."""


class InvalidCursorError(SteadyDBError):
    """Database cursor is invalid."""


InvalidCursor = InvalidCursorError


def connect(
        creator, maxusage=None, setsession=None,
        failures=None, ping=1, closeable=True, *args, **kwargs):
    """Create a "tough" connection.

    creator: either an arbitrary function returning new DB-API 2 connection
        objects or a DB-API 2 compliant database module
    maxusage: maximum usage limit for the underlying DB-API 2 connection
        (number of database operations, 0 or None means unlimited usage)
    setsession: optional list of SQL commands that may serve to prepare
        the session, e.g. ["set datestyle to german", ...]
    failures: an optional exception class or a tuple of exception classes
        for which the failover mechanism shall be applied
    ping: determines when the connection should be checked with ping()
        (0 = None = never, 1 = default = when requested,
        2 = when a cursor is created, 4 = when a query is executed,
        7 = always, and all other bit combinations of these values)
    closeable: if this is set to false, then closing the connection will
        be silently ignored, but by default the connection can be closed
    args, kwargs: the parameters that shall be passed to the creator
        function or the connection constructor of the DB-API 2 module
    """
    return SteadyDBConnection(
        creator, maxusage, setsession,
        failures, ping, closeable, *args, **kwargs)


class SteadyDBConnection:
    """A "tough" version of DB-API 2 connections."""

    version = __version__

    def __init__(
            self, creator, maxusage=None, setsession=None,
            failures=None, ping=1, closeable=True, *args, **kwargs):
        """Create a "tough" DB-API 2 connection."""
        self._con = None
        self._closed = True
        self._transaction = False
        self._ping = 0
        self._usage = 0
        # find out what kind of creator we have
        try:
            self._creator = creator.connect
            self._dbapi = creator
        except AttributeError:
            self._creator = creator
            self._dbapi = getattr(creator, 'dbapi', None)
            if self._dbapi is None:
                module = sys.modules.get(getattr(creator, '__module__', None))
                if module is not None and \
                        getattr(module, 'connect', None) is creator:
                    self._dbapi = module
        if not callable(self._creator):
            raise TypeError(f"{creator!r} is not a connection factory")
        self._threadsafety = getattr(creator, 'threadsafety', None)
        if self._threadsafety is None:
            self._threadsafety = getattr(self._dbapi, 'threadsafety', None)
        self._failures = self._find_failures(failures, creator)
        self._failure = self._failures[0] if self._failures else Exception
        if not self._failures:
            self._failures = (Exception,)
        self._maxusage = maxusage or 0
        if setsession:
            self._setsession_sql = tuple(setsession)
        else:
            self._setsession_sql = None
        self._ping_mode = ping or 0
        self._closeable = closeable
        self._args, self._kwargs = args, kwargs
        self._store(self._create())

    def _find_failures(self, failures, creator):
        """Determine the exception classes that trigger a reconnect."""
        if failures is not None:
            if isinstance(failures, type) and issubclass(
                    failures, BaseException):
                return (failures,)
            return tuple(failures)
        for source in (self._dbapi, creator, self._creator):
            try:
                return (source.OperationalError, source.InternalError)
            except AttributeError:
                continue
        return ()

# @@CONT@@
