"""SteadyPg - hardened classic PyGreSQL connections.

Implements steady connections to a PostgreSQL database based on the
classic PyGreSQL (pg) module.  The connections are hardened against
usage limits and connection loss by transparently reopening the
underlying database connection whenever it becomes unusable.

The pg module is imported lazily so that this module can be imported
even when PyGreSQL is not installed (it is only needed when actually
creating connections).

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

import threading

__all__ = ['SteadyPgError', 'SteadyPgConnection', 'SteadyPgCursor']


class SteadyPgError(Exception):
    """General SteadyPg error."""


def _import_pg():
    """Import the classic PyGreSQL pg module (lazily)."""
    import pg
    return pg


class SteadyPgConnection:
    """Class implementing steady classic PyGreSQL connections."""

    version = '3.1.0'

    def __init__(
            self, maxusage=None, setsession=None, failures=None,
            closeable=True, *args, **kwargs):
        """Create a steady classic PyGreSQL connection.

        maxusage: maximum usage limit for the underlying connection
            (number of queries, 0 or None means unlimited)
        setsession: an optional list of SQL commands that may serve to
            prepare the session, e.g. ["set datestyle to german", ...]
        failures: an optional exception class or a tuple of exception
            classes for which the connection failover shall be applied
        closeable: if this is set to false, then closing the connection
            will be silently ignored, but by default it can be closed
        args, kwargs: the parameters that shall be passed to the
            pg.DB constructor (e.g. dbname, host, port, user, passwd)
        """
        # allow the spec-style positional call (maxusage, setsession,
        # closeable) as well as the full form including failures
        if isinstance(failures, bool):
            closeable = failures
            failures = None
        self.db = None
        self._closed = True
        self._lock = threading.RLock()
        self._pg = _import_pg()
        self._maxusage = maxusage
        self._setsession_sql = tuple(setsession or ())
        if failures is None:
            failures = tuple(
                error for error in (
                    getattr(self._pg, name, None)
                    for name in ('InternalError', 'DatabaseError'))
                if isinstance(error, type) and issubclass(error, Exception))
        elif isinstance(failures, type) and issubclass(failures, Exception):
            failures = (failures,)
        self._failures = tuple(failures)
        self._ping = kwargs.pop('ping', 1) or 0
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
        """Create a new connection using the pg.DB constructor."""
        with self._lock:
            db = self._pg.DB(*self._args, **self._kwargs)
            self.db = db
            self._closed = False
            self._usage = 0
            try:
                self._setsession(db)
            except Exception:
                self._close()
                raise

    def _setsession(self, db=None):
        """Execute the SQL commands for session preparation."""
        if db is None:
            db = self.db
        for sql in self._setsession_sql:
            db.query(sql)

    def _close(self):
        """Close the tough connection."""
        try:
            self.db.close()
        except Exception:
            pass
        self.db = None
        self._transaction = False
        self._closed = True

    def _reset(self, force=False):
        """Reset a tough connection.

        Reset the session if forced or no transaction is running,
        and close the connection if forced.
        """
        if not self._transaction or force:
            try:
                self.db.reset()
            except Exception:
                try:
                    self.db.query('rollback')
                except Exception:
                    pass
            if force:
                self._close()

    def _get_db(self):
        """Get the underlying connection, creating it if necessary."""
        with self._lock:
            if self._closed or self.db is None:
                self._create()
            elif not (getattr(self.db, 'valid', True)
                      and getattr(self.db, 'status', True)):
                self._reset(force=True)
                self._create()
            return self.db

    def _ping_check(self, ping=1, reopen=True):
        """Check whether the connection is still alive.

        If it is not alive and reopen is true, it will be reopened.
        """
        if ping & self._ping:
            db = self._get_db()
            try:
                db.query('select 1')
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

    def reopen(self):
        """Reopen the steady connection."""
        with self._lock:
            self._close()
            self._create()

    def reset(self):
        """Reset the connection (rollback and reset the session)."""
        db = self._get_db()
        try:
            db.reset()
        except AttributeError:
            db.query('rollback')
        self._transaction = False

    def begin(self, sql='begin'):
        """Begin a transaction explicitly."""
        db = self._get_db()
        self._transaction = True
        db.query(sql)

    def end(self, sql='commit'):
        """End (commit) the current transaction."""
        self._get_db().query(sql)
        self._transaction = False

    def commit(self, sql='commit'):
        """Commit the current transaction."""
        self._get_db().query(sql)
        self._transaction = False

    def rollback(self, sql='rollback'):
        """Rollback the current transaction."""
        self._get_db().query(sql)
        self._transaction = False

    def cancel(self):
        """Cancel the current database operation."""
        self._get_db().cancel()

    def get_tables(self, *args, **kwargs):
        """Get the list of tables in the database."""
        return self._get_db().get_tables(*args, **kwargs)

    def cursor(self, *args, **kwargs):
        """Return a DB-API 2 style cursor using this connection.

        This provides the DB-API 2 interface in addition to the
        classic PyGreSQL API (query, get_tables, etc.).
        """
        self._ping_check(2)
        return SteadyPgCursor(self)

    def _get_tough_method(self, name):
        """Return a "tough" version of a connection method.

        The tough version checks the usage limit and reopens the
        connection transparently when a failover exception occurs,
        retrying the operation once.
        """
        def tough_method(*args, **kwargs):
            if self._maxusage and self._usage >= self._maxusage:
                self._reset(force=True)
                self._create()
            try:
                self._ping_check(4)
                result = getattr(self._get_db(), name)(*args, **kwargs)
            except self._failures:
                self._reset(force=True)
                self._create()
                result = getattr(self.db, name)(*args, **kwargs)
            self._usage += 1
            return result

        return tough_method

    def __getattr__(self, name):
        """Make the connection methods available, hardening query."""
        if name in ('query', 'reinitialize'):
            return self._get_tough_method(name)
        return getattr(self.db, name)

    def __del__(self):
        """Delete the steady connection and close the underlying one."""
        try:
            self._close()
        except Exception:
            pass


class SteadyPgCursor:
    """DB-API 2 style cursor wrapping a classic PyGreSQL connection.

    Queries are executed via the tough query method of the underlying
    SteadyPgConnection, so usage limits and failover apply as usual.
    """

    def __init__(self, con):
        """Create a DB-API 2 cursor for a steady PyGreSQL connection."""
        self._con = con
        self._rows = []
        self._pos = 0
        self._closed = False
        self.description = None
        self.rowcount = -1
        self.arraysize = 1

    def __enter__(self):
        """Enter the runtime context of the cursor."""
        return self

    def __exit__(self, *exc):
        """Exit the runtime context, closing the cursor."""
        self.close()

    def _escape(self, value):
        """Escape a parameter value for inclusion in an SQL command."""
        if value is None:
            return 'null'
        if isinstance(value, bool):
            return 'true' if value else 'false'
        if isinstance(value, (int, float)):
            return str(value)
        if isinstance(value, bytes):
            value = value.decode('utf-8', 'replace')
        text = str(value).replace('\\', '\\\\').replace("'", "''")
        return f"'{text}'"

    def _format(self, sql, params):
        """Interpolate parameters into the SQL command safely."""
        if params is None:
            return sql
        if isinstance(params, dict):
            return sql % {
                key: self._escape(value) for key, value in params.items()}
        return sql % tuple(self._escape(value) for value in params)

    def execute(self, sql, params=None):
        """Execute a database command, storing the result rows."""
        if self._closed:
            raise SteadyPgError('Cursor is not valid.')
        result = self._con.query(self._format(sql, params))
        if result is None:
            rows = []
        elif hasattr(result, 'getresult'):
            # classic pg.Query result object
            rows = [tuple(row) for row in result.getresult()]
        elif isinstance(result, (list, tuple)):
            rows = [
                tuple(row) if isinstance(row, (list, tuple)) else (row,)
                for row in result]
        else:
            # scalar result (single row, single column)
            rows = [(result,)]
        self._rows = rows
        self._pos = 0
        self.rowcount = len(rows)

    def executemany(self, sql, seq_of_params):
        """Execute a database command against many parameter sets."""
        for params in seq_of_params:
            self.execute(sql, params)

    def callproc(self, procname, params=()):
        """Call a database procedure."""
        args = ', '.join(self._escape(value) for value in params)
        self.execute(f'select {procname}({args})')
        return params

    def fetchone(self):
        """Fetch the next row of the query result."""
        if self._closed:
            raise SteadyPgError('Cursor is not valid.')
        if self._pos >= len(self._rows):
            return None
        row = self._rows[self._pos]
        self._pos += 1
        return row

    def fetchmany(self, size=None):
        """Fetch the next set of rows of the query result."""
        if size is None:
            size = self.arraysize
        rows = self._rows[self._pos:self._pos + size]
        self._pos += len(rows)
        return rows

    def fetchall(self):
        """Fetch all remaining rows of the query result."""
        rows = self._rows[self._pos:]
        self._pos = len(self._rows)
        return rows

    def close(self):
        """Close the cursor."""
        self._closed = True
        self._rows = []
        self._pos = 0

    def __iter__(self):
        """Make the cursor iterable."""
        return self

    def __next__(self):
        row = self.fetchone()
        if row is None:
            raise StopIteration
        return row

    next = __next__

