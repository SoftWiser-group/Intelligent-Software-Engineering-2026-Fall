"""SteadyPg - hardened classic PyGreSQL connections.

Implements steady connections to a PostgreSQL database using the
classic PyGreSQL API (the pg module).  The connection is transparently
reopened when it is closed, lost or used too often.

Usage::

    from dbutils.steady_pg import SteadyPgConnection
    db = SteadyPgConnection(10, ['set timezone to UTC'],
                            dbname='mydb', user='myuser')
    result = db.query('select ...')
    db.close()

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

__all__ = ['SteadyPgError', 'SteadyPgConnection']


class SteadyPgError(Exception):
    """General SteadyPg error."""


class SteadyPgConnection:
    """Class implementing steady connections to PostgreSQL.

    The underlying connection is a classic PyGreSQL pg.DB object that
    is transparently reopened whenever it is closed, lost or has been
    used more often than the given maximum number of uses.
    """

    version = 'DBUtils 3.1.0'

    def __init__(
        self, maxusage=None, setsession=None, closeable=True, *args, **kwargs
    ):
        """Create a steady PostgreSQL connection.

        maxusage: maximum number of reuses of a single connection
            (number of database operations, 0 or None = unlimited)
        setsession: optional list of SQL commands that may serve to
            prepare the session, e.g. ['set datestyle to german', ...]
        closeable: if this is set to false, then closing the connection
            will be silently ignored, but by default it can be closed
        args, kwargs: the parameters that shall be passed to the
            constructor of the classic PyGreSQL pg.DB class
        """
        # import lazily so that the module can be imported without PyGreSQL
        from pg import DB

        self._DB = DB
        self._maxusage = maxusage
        self._setsession_sql = tuple(setsession) if setsession else ()
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        self._usage = 0
        self._transaction = False
        self._closed = True
        self.db = None
        self._create()
        self._closed = False

    # -- internal connection handling ------------------------------------

    def _create(self):
        """Create a new underlying connection and prepare the session."""
        self.db = self._DB(*self._args, **self._kwargs)
        self._usage = 0
        self._setsession()

    def _setsession(self):
        """Execute the SQL commands for session preparation."""
        for sql in self._setsession_sql:
            self.db.query(sql)

    def _close(self):
        """Close the underlying connection (ignore errors)."""
        if self.db is not None:
            try:
                self.db.close()
            except Exception:  # noqa: BLE001
                pass
        self.db = None
        self._transaction = False

    def _ensure_open(self):
        """Make sure that the underlying connection is open."""
        if self.db is None or self._closed:
            self._create()
            self._closed = False

    # -- public classic PyGreSQL compatible interface --------------------

    def close(self):
        """Close the steady connection.

        If the connection is not closeable, this only resets it.
        """
        if self._closeable:
            self._close()
            self._closed = True
        else:
            self.reset()

    def reopen(self):
        """Reopen the steady connection and reset the usage counter."""
        if self.db is not None:
            try:
                self.db.reopen()
            except Exception:  # noqa: BLE001
                self._close()
                self.db = self._DB(*self._args, **self._kwargs)
        else:
            self.db = self._DB(*self._args, **self._kwargs)
        self._usage = 0
        self._transaction = False
        self._closed = False
        self._setsession()

    def reset(self):
        """Reset the underlying connection."""
        self._ensure_open()
        self.db.reset()
        self._transaction = False

    def query(self, command, *args, **kwargs):
        """Execute a query, transparently reopening on failure."""
        self._ensure_open()
        if self._maxusage and self._usage >= self._maxusage:
            self.reopen()
        try:
            result = self.db.query(command, *args, **kwargs)
        except Exception:
            if self._transaction:
                raise
            self.reopen()
            result = self.db.query(command, *args, **kwargs)
        self._usage += 1
        return result

    def begin(self, *args, **kwargs):
        """Start a transaction explicitly."""
        self._ensure_open()
        self._transaction = True
        try:
            begin = self.db.begin
        except AttributeError:
            self.db.query('begin', *args, **kwargs)
        else:
            begin(*args, **kwargs)

    def end(self, *args, **kwargs):
        """Commit the current transaction."""
        self._ensure_open()
        try:
            end = self.db.end
        except AttributeError:
            self.db.query('end', *args, **kwargs)
        else:
            end(*args, **kwargs)
        self._transaction = False

    def commit(self, *args, **kwargs):
        """Commit the current transaction."""
        self._ensure_open()
        try:
            commit = self.db.commit
        except AttributeError:
            self.db.query('commit', *args, **kwargs)
        else:
            commit(*args, **kwargs)
        self._transaction = False

    def rollback(self, *args, **kwargs):
        """Rollback the current transaction."""
        self._ensure_open()
        try:
            rollback = self.db.rollback
        except AttributeError:
            self.db.query('rollback', *args, **kwargs)
        else:
            rollback(*args, **kwargs)
        self._transaction = False

    @property
    def num_queries(self):
        """Number of queries executed on the underlying connection."""
        return self.db.num_queries

    @property
    def session(self):
        """Session state of the underlying connection."""
        return self.db.session

    @property
    def status(self):
        """Status of the underlying connection."""
        return bool(self.db is not None and self.db.status)

    def __getattr__(self, name):
        """Delegate unknown attributes to the underlying pg.DB object."""
        db = self.__dict__.get('db')
        if db is None:
            raise AttributeError(name)
        return getattr(db, name)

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
