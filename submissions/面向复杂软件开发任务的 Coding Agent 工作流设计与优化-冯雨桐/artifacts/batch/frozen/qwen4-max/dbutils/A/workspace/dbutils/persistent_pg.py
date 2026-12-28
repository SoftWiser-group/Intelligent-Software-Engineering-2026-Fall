"""PersistentPg - persistent classic PyGreSQL connections.

Implements steady, thread-affine connections to PostgreSQL using the
DB-API 2 compliant PyGreSQL interface (the pgdb module).

Usage::

    from dbutils.persistent_pg import PersistentPg
    persist = PersistentPg(1000, dbname='mydb')
    db = persist.connection()  # same connection within the same thread

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

from .persistent_db import PersistentDB

__all__ = ['PersistentPgError', 'NotSupportedError', 'PersistentPg']


class PersistentPgError(Exception):
    """General PersistentPg error."""


class NotSupportedError(PersistentPgError):
    """DB-API module not supported by PersistentPg."""


class PersistentPg:
    """Generator for persistent classic PyGreSQL connections.

    After you have created the connection pool, you can use
    connection() to get thread-affine, steady PostgreSQL connections.
    """

    version = 'DBUtils 3.1.0'

    def __init__(
        self,
        maxusage=None,
        setsession=None,
        failures=None,
        ping=1,
        closeable=False,
        threadlocal=None,
        *args,
        **kwargs,
    ):
        """Set up the persistent PostgreSQL connection generator.

        maxusage: maximum number of reuses of a single connection
        setsession: optional list of SQL commands for session preparation
        failures: optional exception class(es) triggering the failover
        ping: determines when the connection should be checked
        closeable: whether closing connections shall be allowed
        threadlocal: an optional class for representing thread-local data
        args, kwargs: parameters passed to the pgdb connect function
        """
        # import lazily so that the module can be imported without PyGreSQL
        from pgdb import connect

        self._persist = PersistentDB(
            creator=connect,
            maxusage=maxusage,
            setsession=setsession,
            failures=failures,
            ping=ping,
            closeable=closeable,
            threadlocal=threadlocal,
            *args,
            **kwargs,
        )

    def steady_connection(self):
        """Get a steady, non-persistent PostgreSQL connection."""
        return self._persist.steady_connection()

    def connection(self, shareable=False):
        """Get a steady, persistent PostgreSQL connection."""
        return self._persist.connection(shareable)

    def dedicated_connection(self):
        """Alias for connection()."""
        return self._persist.dedicated_connection()

    def close(self):
        """Close the persistent connection of the current thread."""
        try:
            con = self._persist.thread.connection
        except AttributeError:
            return
        con._close()
        con._closed = True
        del self._persist.thread.connection
