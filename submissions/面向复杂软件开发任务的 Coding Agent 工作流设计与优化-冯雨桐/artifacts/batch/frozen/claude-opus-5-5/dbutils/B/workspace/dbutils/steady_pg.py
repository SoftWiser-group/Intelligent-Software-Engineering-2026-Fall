"""SteadyPg - hardened classic PyGreSQL connections.

Implements steady connections to a PostgreSQL database using the
classic (not DB-API 2 compliant) PyGreSQL API. The connection is
transparently reopened when it has been closed, when the database
connection has been lost, or when it has been used more often than an
optional usage limit. Only methods that query the database (``query``,
``get_tables``, ``insert``, ...) count as uses and trigger a reopen.

Usage::

    from dbutils.steady_pg import SteadyPgConnection

    db = SteadyPgConnection(10000, ["set datestyle to german"],
                            host='localhost', dbname='mydb')

Inside a transaction (started with ``db.begin()``), errors are raised
instead of being hidden by a transparent reconnect.
"""

from . import __version__

__all__ = ['SteadyPgConnection', 'SteadyPgError', 'InvalidConnectionError']


class SteadyPgError(Exception):
    """General SteadyPg error."""


class InvalidConnectionError(SteadyPgError):
    """Database connection is invalid."""


# deprecated alias name
InvalidConnection = InvalidConnectionError


def _pg_connection_class():
    """Return the PyGreSQL connection class (imported on first use).

    PyGreSQL is an optional dependency, so it is only imported when a
    connection is actually created.
    """
    try:
        from pg import DB
    except ImportError as error:
        raise ImportError(
            "The PyGreSQL 'pg' module is required for SteadyPg"
            " (install DBUtils[pg]).") from error
    return DB


def _setsession_tuple(setsession):
    """Normalize the setsession parameter to a tuple of SQL commands."""
    if setsession is None:
        return None
    if isinstance(setsession, str):
        return (setsession,)
    return tuple(setsession)


# methods of the classic PyGreSQL DB class that access the database
_TOUGH_METHODS = frozenset((
    'query', 'query_formatted', 'get', 'insert', 'update', 'upsert',
    'delete', 'truncate', 'inserttable', 'get_tables', 'get_attnames',
    'get_databases', 'get_relations', 'get_as_list', 'get_as_dict'))


class SteadyPgConnection:
    """Class representing steady connections to a PostgreSQL database.

    Underlying the connection is a classic PyGreSQL pg API database
    connection which is reset if the connection is lost or used too often.
    """

    version = __version__

    def __init__(
            self, maxusage=None, setsession=None, closeable=True,
            *args, **kwargs):
        """Create a "tough" PostgreSQL connection.

        maxusage: maximum usage limit for the underlying PyGreSQL connection
            (number of uses, 0 or None means unlimited usage)
            When this limit is reached, the connection is automatically reset.
        setsession: optional list of SQL commands that may serve to prepare
            the session, e.g. ["set datestyle to ...", "set time zone ..."]
        closeable: if this is set to false, then closing the connection will
            be silently ignored, but by default the connection can be closed
        args, kwargs: the parameters that shall be used to establish
            the PostgreSQL connections with PyGreSQL using pg.DB()
        """
        # basic initialization to make finalizer work
        self._con = None
        self._closed = True
        # proper initialization of the connection
        if maxusage is None:
            maxusage = 0
        if not isinstance(maxusage, int):
            raise TypeError("'maxusage' must be an integer value.")
        self._maxusage = maxusage
        self._setsession_sql = _setsession_tuple(setsession)
        self._closeable = closeable
        self._con = _pg_connection_class()(*args, **kwargs)
        self._transaction = False
        self._closed = False
        self._setsession()
        self._usage = 0

    def __enter__(self):
        """Enter the runtime context. This will start a transaction."""
        self.begin()
        return self

    def __exit__(self, *exc):
        """Exit the runtime context. This will end the transaction."""
        if exc[0] is None and exc[1] is None and exc[2] is None:
            self.commit()
        else:
            self.rollback()

    def _setsession(self):
        """Execute the SQL commands for session preparation."""
        if self._setsession_sql:
            for sql in self._setsession_sql:
                self._con.query(sql)

    def _close(self):
        """Close the tough connection.

        You can always close a tough connection with this method,
        and it will not complain if you close it more than once.
        """
        if not self._closed:
            try:
                self._con.close()
            except Exception:  # noqa: S110
                pass
            self._transaction = False
            self._closed = True

    def close(self):
        """Close the tough connection.

        You are allowed to close a tough connection by default,
        and it will not complain if you close it more than once.

        You can disallow closing connections by setting
        the closeable parameter to something false.  In this case,
        closing tough connections will be silently ignored.
        """
        if self._closeable:
            self._close()
        elif self._transaction:
            self.reset()

    def _alive(self):
        """Check whether the underlying connection is open and alive."""
        if self._closed:
            return False
        try:
            return bool(self._con.db.status)
        except Exception:
            return False

    def _ping_check(self, ping=1, reconnect=True):  # noqa: ARG002
        """Check the connection status and reset it if it is not alive.

        Connections inside a transaction are never reset.
        Returns whether the connection is (now) alive.
        """
        alive = self._alive()
        if not alive and reconnect and not self._transaction:
            try:
                self.reset()
            except Exception:  # noqa: S110
                pass
            alive = self._alive()
        return alive

    def reopen(self):
        """Reopen the tough connection.

        It will not complain if the connection cannot be reopened.
        """
        try:
            self._con.reopen()
        except Exception:
            if self._transaction:
                self._transaction = False
                try:
                    self._con.query('rollback')
                except Exception:  # noqa: S110
                    pass
        else:
            self._transaction = False
            self._closed = False
            self._setsession()
            self._usage = 0

    def reset(self):
        """Reset the tough connection.

        If a reset is not possible, tries to reopen the connection.
        It will not complain if the connection is already closed.
        """
        try:
            if self._closed:
                raise InvalidConnectionError
            self._con.reset()
        except Exception:
            try:
                self.reopen()
            except Exception:
                try:
                    self.rollback()
                except Exception:  # noqa: S110
                    pass
        else:
            self._transaction = False
            self._setsession()
            self._usage = 0

    def _transaction_command(self, command, sql):
        """Run a transaction command via the pg.DB method or a query.

        A custom SQL command is always sent as a query; otherwise the
        corresponding pg.DB method is used if the connection provides it.
        """
        if sql:
            return self._con.query(sql)
        method = getattr(self._con, command, None)
        if method is None:
            return self._con.query(command)
        return method()

    def begin(self, sql=None):
        """Begin a transaction."""
        self._transaction = True
        return self._transaction_command('begin', sql)

    def end(self, sql=None):
        """Commit the current transaction."""
        self._transaction = False
        return self._transaction_command('end', sql)

    def commit(self, sql=None):
        """Commit the current transaction."""
        self._transaction = False
        return self._transaction_command('commit', sql)

    def rollback(self, sql=None):
        """Rollback the current transaction."""
        self._transaction = False
        return self._transaction_command('rollback', sql)

    def _get_tough_method(self, name):
        """Return a "tough" version of a connection class method.

        The tough version checks whether the connection is bad (lost)
        and automatically and transparently tries to reset the connection
        if this is the case (for instance, the database has been restarted).
        """
        def tough_method(*args, **kwargs):
            transaction = self._transaction
            if not transaction:
                if not self._alive() or (
                        self._maxusage and self._usage >= self._maxusage):
                    self.reset()  # reset or reopen the connection
            try:
                result = getattr(self._con, name)(*args, **kwargs)
            except Exception:
                if transaction:  # inside a transaction
                    self._transaction = False
                    raise  # propagate the error
                if self._alive():  # if it was not a connection problem
                    raise  # then propagate the error
                self.reset()  # reset the connection
                result = getattr(self._con, name)(*args, **kwargs)
            self._usage += 1
            return result
        return tough_method

    def query(self, *args, **kwargs):
        """Execute a query, reconnecting transparently if needed."""
        return self._get_tough_method('query')(*args, **kwargs)

    def get_tables(self, *args, **kwargs):
        """Get the list of tables, reconnecting transparently if needed."""
        return self._get_tough_method('get_tables')(*args, **kwargs)

    def __getattr__(self, name):
        """Inherit the members of the standard connection class.

        Some methods are made "tough" methods that can transparently
        reset the connection if it has been lost or used too often.
        """
        con = self.__dict__.get('_con')
        if con is not None:
            if name in _TOUGH_METHODS:
                return self._get_tough_method(name)
            return getattr(con, name)
        raise InvalidConnectionError

    def __del__(self):
        """Delete the steady connection."""
        try:
            self._close()  # make sure the connection is closed
        except:  # noqa: E722, S110
            pass
