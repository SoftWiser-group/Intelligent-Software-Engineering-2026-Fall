"""PersistentDB - persistent DB-API 2 connections.

Implements steady, thread-affine DB-API 2 connections.

The first time a connection is requested within a thread, a new
steady connection is created and stored in thread-local storage.
Every further request from the same thread returns the very same
connection, so that the same thread always uses the same connection.

Usage::

    from dbutils.persistent_db import PersistentDB
    persist = PersistentDB(pgdb, 1000, database='mydb')
    db = persist.connection()  # same connection within the same thread
    cursor = db.cursor()
    cursor.execute('select ...')
    cursor.close()
    db.close()  # silently ignored unless closeable was set

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

from threading import local

from .steady_db import SteadyDBConnection

__all__ = [
    'PersistentDBError',
    'NotSupportedError',
    'PersistentDB',
    'local',
]


class PersistentDBError(Exception):
    """General PersistentDB error."""


class NotSupportedError(PersistentDBError):
    """DB-API module not supported by PersistentDB."""


class PersistentDB:
    """Generator for persistent DB-API 2 connections.

    After you have created the connection pool, you can use
    connection() to get thread-affine, steady DB-API 2 connections.
    """

    version = 'DBUtils 3.1.0'

    def __init__(
        self,
        creator,
        maxusage=None,
        setsession=None,
        failures=None,
        ping=1,
        closeable=False,
        threadlocal=None,
        *args,
        **kwargs,
    ):
        """Set up the persistent DB-API 2 connection generator.

        creator: either an arbitrary function returning new DB-API 2
            connection objects or a DB-API 2 compliant database module
        maxusage: maximum number of reuses of a single connection
            (number of database operations, 0 or None = unlimited)
        setsession: optional list of SQL commands that may serve to
            prepare the session, e.g. ['set datestyle to german', ...]
        failures: an optional exception class or a tuple of exception
            classes for which the connection failover shall be activated
        ping: determines when the connection should be checked with ping()
            (0 = None = never, 1 = default = whenever requested,
            2 = when a cursor is created, 4 = when a query is executed,
            7 = always, and all other bit combinations of these values)
        closeable: if this is set to true, then closing connections will
            be allowed, but by default it will be silently ignored
        threadlocal: an optional class for representing thread-local data
            that will be used instead of our Python implementation
        args, kwargs: the parameters that shall be passed to the
            creator function or the connect function of the DB-API 2
            module in order to establish the database connection
        """
        try:
            threadsafety = creator.threadsafety
        except AttributeError:
            threadsafety = 2 if callable(creator) else 0
        if not threadsafety:
            raise NotSupportedError('Database module is not thread-safe.')
        try:
            self._creator = creator.connect
        except AttributeError:
            self._creator = creator
        self._maxusage = maxusage
        self._setsession = setsession
        self._failures = failures
        self._ping = ping
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        if threadlocal is None:
            self.thread = local()
        elif isinstance(threadlocal, type):
            self.thread = threadlocal()
        else:
            self.thread = threadlocal

    def steady_connection(self):
        """Get a steady, non-persistent DB-API 2 connection."""
        return SteadyDBConnection(
            self._creator,
            self._maxusage,
            self._setsession,
            self._failures,
            self._ping,
            self._closeable,
            *self._args,
            **self._kwargs,
        )

    def connection(self, shareable=False):
        """Get a steady, persistent DB-API 2 connection.

        The shareable parameter exists for compatibility with PooledDB;
        persistent connections are always dedicated to their thread.
        """
        try:
            con = self.thread.connection
        except AttributeError:
            con = self.steady_connection()
            self.thread.connection = con
        con._ping_check()
        return con

    def dedicated_connection(self):
        """Alias for connection()."""
        return self.connection()
