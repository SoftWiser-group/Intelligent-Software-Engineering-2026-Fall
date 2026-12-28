"""PersistentDB - persistent DB-API 2 connections.

Implements steady, persistent DB-API 2 connections to a database.

The connections are thread-affine: the same thread always gets the same
connection, while different threads get different connections.  Closing
a persistent connection will be silently ignored by default, so that the
connection can be reused by the next request handled by the same thread.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from threading import local

from .steady_db import SteadyDBConnection

__all__ = ['PersistentDBError', 'NotSupportedError', 'PersistentDB', 'local']


class PersistentDBError(Exception):
    """General PersistentDB error."""


class NotSupportedError(PersistentDBError):
    """DB-API module not supported by PersistentDB."""


class PersistentDB:
    """Generator for persistent DB-API 2 connections.

    After you have created the connection pool, you can use
    connection() to get thread-affine, steady DB-API 2 connections.
    """

    version = '3.1.0'

    def __init__(
            self, creator, maxusage=None, setsession=None, failures=None,
            ping=1, closeable=False, threadlocal=None, *args, **kwargs):
        """Set up the persistent DB-API 2 connection generator.

        creator: either an arbitrary function returning new DB-API 2
            connection objects or a DB-API 2 compliant database module
        maxusage: maximum number of reuses of a single connection
            (number of database operations, 0 or None means unlimited)
        setsession: optional list of SQL commands for session preparation
        failures: an optional exception class or a tuple of exception
            classes for which the connection failover shall be applied
        ping: determines when the connection should be checked with ping()
            (0 = None = never, 1 = default = whenever requested,
            2 = when a cursor is created, 4 = when a query is executed,
            7 = always, and all other bit combinations of these values)
        closeable: if this is set to true, then closing connections will
            be allowed, but by default it will be silently ignored
        threadlocal: an optional class for representing thread-local data
            that will be used instead of our Python implementation
        args, kwargs: the parameters that shall be passed to the creator
            function or the connection constructor of the DB-API 2 module
        """
        try:
            self._creator = creator.connect
            self._dbapi = creator
        except AttributeError:
            self._creator = creator
            try:
                self._dbapi = creator.dbapi
            except AttributeError:
                self._dbapi = None
        self._maxusage = maxusage
        self._setsession = setsession
        self._failures = failures
        self._ping = ping
        self._closeable = closeable
        self._args, self._kwargs = args, kwargs
        self._thread = (threadlocal or local)()

    def steady_connection(self):
        """Get a steady, non-persistent DB-API 2 connection."""
        return SteadyDBConnection(
            self._creator, self._maxusage, self._setsession,
            self._failures, self._ping, self._closeable,
            *self._args, **self._kwargs)

    def connection(self, shareable=False):
        """Get a steady, persistent DB-API 2 connection.

        The shareable parameter exists only for compatibility with the
        PooledDB connection method; it is ignored here since persistent
        connections are always thread-affine and never shared.
        """
        try:
            con = self._thread.connection
        except AttributeError:
            con = self.steady_connection()
            self._thread.connection = con
        return con

    def dedicated_connection(self):
        """Alias for connection(shareable=False)."""
        return self.connection(False)

    @property
    def thread(self):
        """Get the thread-local data object used by this generator."""
        return self._thread
