"""PersistentPg - persistent classic PyGreSQL connections.

Implements steady, persistent connections to a PostgreSQL database
using the classic PyGreSQL (pg) module.  The connections are
thread-affine: the same thread always gets the same connection.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from threading import local

from .steady_pg import SteadyPgConnection

__all__ = ['PersistentPgError', 'PersistentPg', 'local']


class PersistentPgError(Exception):
    """General PersistentPg error."""


class PersistentPg:
    """Generator for persistent classic PyGreSQL connections.

    After you have created the connection pool, you can use
    connection() to get thread-affine, steady PyGreSQL connections.
    """

    version = '3.1.0'

    def __init__(
            self, maxusage=None, setsession=None, closeable=False,
            threadlocal=None, *args, **kwargs):
        """Set up the persistent PyGreSQL connection generator.

        maxusage: maximum number of reuses of a single connection
            (number of queries, 0 or None means unlimited)
        setsession: optional list of SQL commands for session preparation
        closeable: if this is set to true, then closing connections will
            be allowed, but by default it will be silently ignored
        threadlocal: an optional class for representing thread-local data
        args, kwargs: the parameters that shall be passed to the
            pg.DB constructor
        """
        self._maxusage = maxusage
        self._setsession = setsession
        self._closeable = closeable
        self._args, self._kwargs = args, kwargs
        self._thread = (threadlocal or local)()

    def steady_connection(self):
        """Get a steady, non-persistent PyGreSQL connection."""
        return SteadyPgConnection(
            self._maxusage, self._setsession, None, self._closeable,
            *self._args, **self._kwargs)

    def connection(self, shareable=False):
        """Get a steady, persistent PyGreSQL connection.

        The shareable parameter exists only for compatibility; it is
        ignored since persistent connections are always thread-affine.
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
