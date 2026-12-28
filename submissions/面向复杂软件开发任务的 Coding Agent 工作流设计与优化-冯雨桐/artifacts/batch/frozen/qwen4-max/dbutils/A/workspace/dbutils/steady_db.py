"""SteadyDB - hardened DB-API 2 connections.

Implements steady connections to a database based on an arbitrary
DB-API 2 compliant database interface module.

The connections are transparently reopened when they are closed,
when the database connection is lost, when they are used too often
or when they are older than a given maximum lifetime.

Simple rules:

* The connection is opened lazily or eagerly, but always kept usable.
* If the connection is lost, it is transparently reopened.
* Session preparation commands are replayed after every reconnect.
* Failover exceptions trigger one transparent retry of the operation.

Usage::

    from dbutils.steady_db import connect
    db = connect(pgdb, 10000, ['set datestyle to german'],
                 host='localhost', database='mydb')
    cursor = db.cursor()
    cursor.execute('select ...')
    cursor.close()
    db.close()

Ideas for improvement:

* Add a thread for monitoring the connection health in the background.
* Allow plugging in custom ping strategies.

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

__all__ = [
    'SteadyDBError',
    'InvalidCursorError',
    'SteadyDBConnection',
    'SteadyDBCursor',
    'connect',
]


class SteadyDBError(Exception):
    """General SteadyDB error."""


class InvalidCursorError(SteadyDBError):
    """Invalid cursor."""


class SteadyDBConnection:
    """Class implementing steady DB-API 2 connections.

    Underlying connection is reopened transparently whenever it is
    closed, lost, used too often or fails with a failover exception.
    """

    version = 'DBUtils 3.1.0'

    def __init__(
        self,
        creator,
        maxusage=None,
        setsession=None,
        failures=None,
        ping=1,
        closeable=True,
        *args,
        **kwargs,
    ):
        """Create a steady DB-API 2 connection.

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
        closeable: if this is set to false, then closing the connection
            will be silently ignored, but by default the connection can
            be closed (and will be transparently reopened on next use)
        args, kwargs: the parameters that shall be passed to the
            creator function or the connect function of the DB-API 2
            module in order to establish the database connection
        """
        # basic setup
        self._creator = creator
        self._maxusage = maxusage
        self._setsession_sql = tuple(setsession) if setsession else ()
        self._closeable = closeable
        self._ping = ping or 0
        self._args = args
        self._kwargs = kwargs
        if failures is None:
            try:
                failures = (
                    creator.OperationalError,
                    creator.InterfaceError,
                    creator.InternalError,
                )
            except AttributeError:
                failures = (Exception,)
        self._failureException = failures
        self._transaction = False
        self._closed = True
        self._usage = 0
        self._con = None
        # establish the connection eagerly so it is immediately usable
        self._create()
        self._closed = False

    # -- internal connection handling ------------------------------------

    def _create(self):
        """Create a new underlying connection and prepare the session."""
        creator = self._creator
        try:
            connect = creator.connect
        except AttributeError:
            connect = creator
        self._con = connect(*self._args, **self._kwargs)
        self._usage = 0
        self._setsession(self._con)

    def _setsession(self, con=None):
        """Execute the SQL commands for session preparation."""
        if con is None:
            con = self._con
        if self._setsession_sql:
            cursor = con.cursor()
            for sql in self._setsession_sql:
                cursor.execute(sql)
            cursor.close()

    def _close(self):
        """Close the underlying connection (ignore errors)."""
        if self._con is not None:
            try:
                self._con.close()
            except Exception:  # noqa: BLE001 - closing must never fail
                pass
        self._transaction = False

    def _reopen(self):
        """Close and reopen the underlying connection."""
        self._close()
        self._create()
        self._closed = False

    def _reset(self, force=False):
        """Reset the connection by rolling back an open transaction.

        If force is true, the rollback is always issued, otherwise
        only when a transaction has been explicitly started with begin().
        """
        if not self._closed and (force or self._transaction):
            try:
                self._con.rollback()
            except Exception:  # noqa: BLE001
                pass
            self._transaction = False

    def _ping_check(self, ping=1):
        """Check the connection with ping() and reopen it if it died.

        The ping mask is combined with the configured ping setting;
        the check is only carried out when both have common bits set.
        """
        if not (ping & self._ping):
            return
        if self._con is None or self._closed:
            self._create()
            self._closed = False
            return
        try:
            alive = self._con.ping()
        except (AttributeError, IndexError, TypeError, ValueError):
            # ping() is not supported; try a 'valid' flag if available
            alive = getattr(self._con, 'valid', None)
            if alive is None:
                self._ping = 0  # no way to check the connection
                alive = True
        except Exception:  # noqa: BLE001 - a failing ping means death
            alive = False
        if alive is None:
            alive = True
        if not alive:
            self._reopen()

    def _cursor(self, *args, **kwargs):
        """Return a new underlying cursor, reopening if necessary."""
        if self._con is None or self._closed:
            self._create()
            self._closed = False
        return self._con.cursor(*args, **kwargs)

    # -- public DB-API 2 compatible interface ----------------------------

    def close(self):
        """Close the steady connection.

        If the connection is not closeable, this is silently ignored
        and only an open transaction will be rolled back.
        """
        if self._closeable:
            self._close()
            self._closed = True
        else:
            self._reset()

    def commit(self):
        """Commit any pending transaction."""
        self._con.commit()
        self._transaction = False

    def rollback(self):
        """Rollback any pending transaction."""
        self._con.rollback()
        self._transaction = False

    def begin(self, *args, **kwargs):
        """Start a transaction explicitly."""
        self._transaction = True
        try:
            begin = self._con.begin
        except AttributeError:
            pass
        else:
            begin(*args, **kwargs)

    def cursor(self, *args, **kwargs):
        """Return a new steady cursor using the steady connection."""
        # verify that the connection is alive before creating a cursor
        self._ping_check(3)
        return SteadyDBCursor(self, *args, **kwargs)

    def __getattr__(self, name):
        """Delegate unknown attributes to the underlying connection."""
        con = self.__dict__.get('_con')
        if con is None:
            raise AttributeError(name)
        return getattr(con, name)

    def __enter__(self):
        """Enter the runtime context (the connection itself)."""
        return self

    def __exit__(self, *exc):
        """Commit on success, rollback when an exception happened."""
        if exc[0] is None:
            self.commit()
        else:
            self.rollback()
        return False

    def __del__(self):
        """Close the underlying connection when garbage collected."""
        try:
            self._close()
        except Exception:  # noqa: BLE001
            pass


class SteadyDBCursor:
    """Class implementing steady DB-API 2 cursors.

    The cursor transparently recreates the underlying cursor and
    retries the operation once when a failover exception happens.
    """

    def __init__(self, con, *args, **kwargs):
        """Create a steady cursor using a steady connection."""
        self._steady_con = con
        self._args = args
        self._kwargs = kwargs
        self._cursor = None
        self._underlying = None
        try:
            self._cursor = con._cursor(*args, **kwargs)
            self._underlying = con._con
        except Exception:
            if con._transaction:
                raise
            con._reopen()
            self._cursor = con._cursor(*args, **kwargs)
            self._underlying = con._con

    def _ensure_cursor(self):
        """Recreate the underlying cursor if the connection changed."""
        con = self._steady_con
        if self._cursor is None or self._underlying is not con._con:
            self._cursor = con._cursor(*self._args, **self._kwargs)
            self._underlying = con._con

    def _execute(self, operation, params=None):
        """Execute a database operation with automatic failover."""
        con = self._steady_con
        con._ping_check(4)
        if con._maxusage and con._usage >= con._maxusage:
            # the connection has been used too often; renew it
            con._reopen()
        self._ensure_cursor()
        try:
            if params is None:
                self._cursor.execute(operation)
            else:
                self._cursor.execute(operation, params)
        except con._failureException:
            if con._transaction:
                raise
            con._reopen()
            self._ensure_cursor()
            if params is None:
                self._cursor.execute(operation)
            else:
                self._cursor.execute(operation, params)
        con._usage += 1

    def close(self):
        """Close the steady cursor."""
        if self._cursor is not None:
            try:
                self._cursor.close()
            except Exception:  # noqa: BLE001
                pass
            self._cursor = None

    def execute(self, operation, params=None):
        """Execute a database operation (query or command)."""
        self._execute(operation, params)

    def executemany(self, operation, seq_of_params):
        """Execute a database operation with many parameter sets."""
        con = self._steady_con
        con._ping_check(4)
        if con._maxusage and con._usage >= con._maxusage:
            con._reopen()
        self._ensure_cursor()
        try:
            self._cursor.executemany(operation, seq_of_params)
        except con._failureException:
            if con._transaction:
                raise
            con._reopen()
            self._ensure_cursor()
            self._cursor.executemany(operation, seq_of_params)
        con._usage += 1

    def callproc(self, procname, params=None):
        """Call a stored database procedure with the given name."""
        con = self._steady_con
        con._ping_check(4)
        if con._maxusage and con._usage >= con._maxusage:
            con._reopen()
        self._ensure_cursor()
        try:
            if params is None:
                result = self._cursor.callproc(procname)
            else:
                result = self._cursor.callproc(procname, params)
        except con._failureException:
            if con._transaction:
                raise
            con._reopen()
            self._ensure_cursor()
            if params is None:
                result = self._cursor.callproc(procname)
            else:
                result = self._cursor.callproc(procname, params)
        con._usage += 1
        return result

    def __getattr__(self, name):
        """Delegate unknown attributes to the underlying cursor."""
        cursor = self.__dict__.get('_cursor')
        if cursor is None:
            raise AttributeError(name)
        return getattr(cursor, name)

    def __iter__(self):
        """Make the cursor iterable over its result rows."""
        return iter(self._cursor)

    def __enter__(self):
        """Enter the runtime context (the cursor itself)."""
        return self

    def __exit__(self, *exc):
        """Close the cursor upon leaving the runtime context."""
        self.close()
        return False

    def __del__(self):
        """Close the underlying cursor when garbage collected."""
        try:
            self.close()
        except Exception:  # noqa: BLE001
            pass


def connect(
    creator,
    maxusage=None,
    setsession=None,
    failures=None,
    ping=1,
    closeable=True,
    *args,
    **kwargs,
):
    """Create a steady DB-API 2 connection.

    This is a convenience function returning a SteadyDBConnection;
    see SteadyDBConnection.__init__ for the meaning of the parameters.
    """
    return SteadyDBConnection(
        creator, maxusage, setsession, failures, ping, closeable,
        *args, **kwargs,
    )
