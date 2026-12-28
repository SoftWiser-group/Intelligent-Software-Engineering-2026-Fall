"""SteadyDB - hardened DB-API 2 connections.

Implements steady connections to a database based on an arbitrary
DB-API 2 compliant database interface module.

The connections are hardened against usage limits and connection loss
by transparently reopening the underlying database connection whenever
it becomes unusable.  Even if the database goes down and is restarted
in the meantime, the connection will be made available again without
breaking the application.

Ideas for improvement:

* Add a thread-safe version of the connection that serializes access.
* Allow a maximum number of failed reconnect attempts.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

import threading

__all__ = [
    'SteadyDBError', 'InvalidCursorError', 'SteadyDBConnection',
    'SteadyDBCursor', 'connect',
]


class SteadyDBError(Exception):
    """General SteadyDB error."""


class InvalidCursorError(SteadyDBError):
    """The cursor is not valid any more."""


def connect(
        creator, maxusage=None, setsession=None, failures=None,
        ping=1, closeable=True, *args, **kwargs):
    """Create a hardened ("steady") DB-API 2 connection.

    creator: either an arbitrary function returning new DB-API 2
        connection objects or a DB-API 2 compliant database module
    maxusage: maximum usage limit for the underlying DB-API 2 connection
        (number of database operations, 0 or None means unlimited)
    setsession: an optional list of SQL commands that may serve to
        prepare the session, e.g. ["set datestyle to german", ...]
    failures: an optional exception class or a tuple of exception classes
        for which the connection failover mechanism shall be applied
    ping: determines when the connection should be checked with ping()
        (0 = None = never, 1 = default = whenever fetched from the pool,
        2 = when a cursor is created, 4 = when a query is executed,
        7 = always, and all other bit combinations of these values)
    closeable: if this is set to false, then closing the connection will
        be silently ignored, but by default the connection can be closed
    args, kwargs: the parameters that shall be passed to the creator
        function or the connection constructor of the DB-API 2 module
    """
    return SteadyDBConnection(
        creator, maxusage, setsession, failures, ping, closeable,
        *args, **kwargs)


class SteadyDBConnection:
    """Class implementing steady DB-API 2 connections."""

    version = '3.1.0'

    def __init__(
            self, creator, maxusage=None, setsession=None, failures=None,
            ping=1, closeable=True, *args, **kwargs):
        """Create a steady DB-API 2 connection."""
        # basic initialization to make finalizer work
        self._con = None
        self._closed = True
        self._lock = threading.RLock()
        # proper initialization of the connection
        try:
            self._creator = creator.connect
            self._dbapi = creator
        except AttributeError:
            # try finding the DB-API 2 module via the connection creator
            self._creator = creator
            try:
                self._dbapi = creator.dbapi
            except AttributeError:
                self._dbapi = None
        self._maxusage = maxusage
        self._setsession_sql = tuple(setsession or ())
        if failures is None:
            failures = tuple(
                error for error in (
                    getattr(self._dbapi, name, None) for name in (
                        'OperationalError', 'InterfaceError', 'InternalError'))
                if isinstance(error, type) and issubclass(error, Exception))
        elif isinstance(failures, type) and issubclass(failures, Exception):
            failures = (failures,)
        self._failures = tuple(failures)
        self._ping = ping or 0
        self._closeable = closeable
        self._args, self._kwargs = args, kwargs
        self._transaction = False
        self._usage = 0
        self._create()

    def __enter__(self):
        """Enter the runtime context of the connection."""
        return self

    def __exit__(self, *exc):
        """Exit the runtime context, committing or rolling back."""
        if exc[0] is None:
            self.commit()
        else:
            self.rollback()

    def _create(self):
        """Create a new connection using the creator function."""
        with self._lock:
            con = self._creator(*self._args, **self._kwargs)
            self._con = con
            self._closed = False
            self._usage = 0
            try:
                self._setsession(con)
            except Exception:
                self._close()
                raise

    def _setsession(self, con=None):
        """Execute the SQL commands for session preparation."""
        if con is None:
            con = self._con
        if self._setsession_sql:
            cursor = con.cursor()
            try:
                for sql in self._setsession_sql:
                    cursor.execute(sql)
            finally:
                cursor.close()

    def _close(self):
        """Close the tough connection.

        You can always close a steady connection with this method,
        even if it is marked as not closeable.
        """
        try:
            self._con.close()
        except Exception:
            pass
        self._transaction = False
        self._closed = True

    def _reset(self, force=False):
        """Reset a tough connection.

        Rollback if forced or no transaction is running,
        and close the connection if forced.
        """
        if not self._transaction or force:
            try:
                self._con.rollback()
            except Exception:
                pass
            if force:
                self._close()

    def _get_con(self):
        """Get the underlying connection, creating it if necessary."""
        with self._lock:
            if self._closed or self._con is None:
                self._create()
            elif not getattr(self._con, 'valid', True):
                # the underlying connection has been marked as invalid;
                # transparently reopen it to keep the application running
                self._reset(force=True)
                self._create()
            return self._con

    def _ping_check(self, ping=1, reopen=True):
        """Check whether the connection is still alive using ping().

        If the connection is not alive and reopen is true,
        the connection will be transparently reopened.
        """
        if ping & self._ping:
            con = self._get_con()
            alive = False
            try:
                ping_method = con.ping
            except AttributeError:
                # ping() is not available; use the validity flags if the
                # driver exposes them, so that no phantom usage is counted
                if hasattr(con, 'valid') or hasattr(con, 'status'):
                    alive = bool(getattr(con, 'valid', True)) and bool(
                        getattr(con, 'status', True))
                else:
                    # no validity flags either; try a simple probe query
                    try:
                        cursor = con.cursor()
                        try:
                            cursor.execute('select 1')
                        finally:
                            cursor.close()
                        alive = True
                    except Exception:
                        alive = False
            else:
                try:
                    ping_method()
                    alive = True
                except Exception:
                    alive = False
            if not alive and reopen:
                self._reset(force=True)
                self._create()

    def close(self):
        """Close the steady connection.

        If the connection is marked as not closeable,
        this will be silently ignored (only resetting it).
        """
        if self._closeable:
            self._close()
        else:
            self._reset()

    def begin(self, *args, **kwargs):
        """Begin a transaction explicitly."""
        con = self._get_con()
        self._transaction = True
        begin = getattr(con, 'begin', None)
        if begin is not None:
            begin(*args, **kwargs)

    def commit(self):
        """Commit any pending transaction."""
        self._get_con().commit()
        self._transaction = False

    def rollback(self):
        """Rollback any pending transaction."""
        self._get_con().rollback()
        self._transaction = False

    def cancel(self):
        """Cancel the current database operation."""
        self._get_con().cancel()

    def cursor(self, *args, **kwargs):
        """Return a new Cursor Object using the connection."""
        self._ping_check(2)
        return SteadyDBCursor(self, *args, **kwargs)

    def __getattr__(self, name):
        """Delegate all other methods to the underlying connection."""
        return getattr(self._con, name)

    @property
    def valid(self):
        """Whether the underlying connection is still valid."""
        return bool(getattr(self._con, 'valid', not self._closed))

    @valid.setter
    def valid(self, value):
        """Mark the underlying connection as valid or invalid."""
        self._con.valid = value

    def __del__(self):
        """Delete the steady connection and close the underlying one."""
        try:
            self._close()
        except Exception:
            pass


class SteadyDBCursor:
    """Class implementing steady DB-API 2 cursors."""

    def __init__(self, con, *args, **kwargs):
        """Create a steady cursor using a steady connection."""
        self._con = con
        self._args, self._kwargs = args, kwargs
        self._cursor = con._get_con().cursor(*args, **kwargs)
        self._closed = False

    def __enter__(self):
        """Enter the runtime context of the cursor."""
        return self

    def __exit__(self, *exc):
        """Exit the runtime context, closing the cursor."""
        self.close()

    def close(self):
        """Close the steady cursor."""
        try:
            self._cursor.close()
        except Exception:
            pass
        self._closed = True

    def _new_cursor(self):
        """Create a fresh cursor after the connection was reopened."""
        self._cursor = self._con._get_con().cursor(
            *self._args, **self._kwargs)

    def _get_tough_method(self, name):
        """Return a "tough" version of a cursor method.

        The tough version checks whether the connection is still usable
        and reopens it transparently if necessary, retrying the operation
        once when a failover exception occurs.
        """
        def tough_method(*args, **kwargs):
            if self._closed:
                raise InvalidCursorError('Cursor is not valid.')
            con = self._con
            # check the usage limit of the underlying connection
            if con._maxusage and con._usage >= con._maxusage:
                con._reset(force=True)
                con._create()
                self._new_cursor()
            try:
                underlying = con._con
                con._ping_check(4)
                if con._con is not underlying:
                    self._new_cursor()
                result = getattr(self._cursor, name)(*args, **kwargs)
            except con._failures:
                # the connection has become unusable; reopen and retry once
                con._reset(force=True)
                con._create()
                self._new_cursor()
                result = getattr(self._cursor, name)(*args, **kwargs)
            con._usage += 1
            return result

        return tough_method

    def __getattr__(self, name):
        """Make the cursor methods available, hardening the tough ones."""
        if name in ('execute', 'executemany', 'callproc'):
            return self._get_tough_method(name)
        if self._closed:
            raise InvalidCursorError('Cursor is not valid.')
        return getattr(self._cursor, name)

    def __iter__(self):
        """Make the cursor iterable."""
        return iter(self._cursor)

    def __del__(self):
        """Delete the steady cursor and close the underlying one."""
        try:
            self.close()
        except Exception:
            pass
