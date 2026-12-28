"""Resilient DB-API 2 connections and cursors."""

from functools import wraps
from threading import RLock

from ._common import ConnectionProxy, close_quietly, driver_candidates, driver_threadsafety


def _sqlite_closed(error):
    return type(error).__module__ == 'sqlite3' and 'closed database' in str(error).lower()


def _synchronized(method):
    @wraps(method)
    def call(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return call


class SteadyDBError(Exception):
    """Base exception for steady database connections."""


class InvalidCursorError(SteadyDBError):
    """An operation was attempted on a closed cursor."""


class SteadyDBConnection(ConnectionProxy):
    """Open a DB-API connection and reconnect outside active transactions."""

    def __init__(self, creator, maxusage=None, setsession=None, failures=None,
                 ping=1, closeable=True, *args, **kwargs):
        connect = getattr(creator, 'connect', creator)
        if not callable(connect):
            raise TypeError('Creator must be a DB-API module or a callable')
        if failures is not None:
            failures = failures if isinstance(failures, tuple) else (failures,)
            if not all(isinstance(error, type) and issubclass(error, Exception)
                       for error in failures):
                raise TypeError('failures must contain exception classes')
        self._creator = creator
        self._connect = connect
        self._args, self._kwargs = args, kwargs
        self._maxusage = maxusage or 0
        self._setsession_sql = tuple(setsession or ())
        self._failures = failures
        self._ping = ping or 0
        self._closeable = closeable
        self._lock = RLock()
        self._con = self._create()
        self._usage = 0
        self._closed = self._transaction = False
        if self._failures is None:
            names = ('OperationalError', 'InterfaceError', 'InternalError')
            if type(self._con).__module__ == 'sqlite3':
                # SQLite uses OperationalError for ordinary statement failures.
                names = ('InterfaceError', 'InternalError')
            self._failures = tuple(dict.fromkeys(
                error for driver in driver_candidates(creator, self._con)
                for name in names
                for error in (getattr(driver, name, None),)
                if isinstance(error, type) and issubclass(error, Exception)))

    def _create(self):
        con = self._connect(*self._args, **self._kwargs)
        try:
            if self._setsession_sql:
                cursor = con.cursor()
                try:
                    for sql in self._setsession_sql:
                        cursor.execute(sql)
                finally:
                    close_quietly(cursor)
        except BaseException:
            close_quietly(con)
            raise
        return con

    def _connection(self):
        return self._con

    def dbapi(self):
        """Return the driver module when discoverable."""
        return next((driver for driver in driver_candidates(self._creator, self._con)
                     if hasattr(driver, 'connect')), None)

    def threadsafety(self):
        """Return the driver's DB-API thread safety level."""
        return driver_threadsafety(self._creator, self._con) or 0

    @_synchronized
    def _in_transaction(self):
        if self._transaction or self._closed:
            return self._transaction
        try:
            return getattr(self._con, 'in_transaction', False) is True
        except Exception as error:
            if not _sqlite_closed(error):
                raise
            return False

    def _close(self):
        if hasattr(self, '_lock'):
            with self._lock:
                if not getattr(self, '_closed', True):
                    self._closed = True
                    self._transaction = False
                    close_quietly(self._con)

    def close(self):
        """Close the physical connection if manual closure is enabled."""
        if self._closeable:
            self._close()

    def __del__(self):
        self._close()

    def _replace(self):
        new = self._create()
        self._close()
        self._con = new
        self._closed = False
        self._usage = 0

    @_synchronized
    def _ping_check(self, ping=1, reconnect=True):
        """Check the driver connection for the selected ping event."""
        if not self._ping & ping:
            return None
        if self._in_transaction():
            return None
        healthy = not self._closed
        check = getattr(self._con, 'ping', None) if healthy else None
        if callable(check):
            try:
                try:
                    result = check(False)
                except TypeError:
                    result = check()
                healthy = result is None or bool(result)
            except Exception:
                healthy = False
        if not healthy and reconnect:
            try:
                self._replace()
            except Exception:
                return False
            return True
        return healthy

    def _prepare(self, ping):
        if self._in_transaction():
            return
        if self._closed or self._maxusage and self._usage >= self._maxusage:
            self._replace()
        else:
            self._ping_check(ping)

    @_synchronized
    def _run(self, operation, ping):
        self._prepare(ping)
        try:
            return operation()
        except Exception as error:
            if self._in_transaction() or not (isinstance(error, self._failures) or _sqlite_closed(error)):
                raise
            try:
                self._replace()
                return operation()
            except Exception:
                raise error.with_traceback(error.__traceback__) from None

    def cursor(self, *args, **kwargs):
        """Create a cursor that follows connection replacements on execution."""
        return SteadyDBCursor(self, *args, **kwargs)

    @_synchronized
    def begin(self, *args, **kwargs):
        """Start an explicit transaction and suspend transparent retries."""
        def begin():
            method = getattr(self._con, 'begin', None)
            if method is not None:
                return method(*args, **kwargs)
            if args or kwargs:
                raise TypeError('The driver does not provide a begin method')
            if not self._in_transaction() and hasattr(self._con, 'in_transaction'):
                cursor = self._con.cursor()
                try:
                    cursor.execute('BEGIN')
                finally:
                    close_quietly(cursor)
            return None

        result = self._run(begin, 0)
        self._transaction = True
        return result

    @_synchronized
    def _finish(self, method):
        try:
            # A reconnect cannot commit or roll back the original transaction.
            return getattr(self._con, method)()
        finally:
            self._transaction = False

    def commit(self):
        return self._finish('commit')

    def rollback(self):
        return self._finish('rollback')

    @_synchronized
    def _reset(self, force=False):
        if not self._closed and (force or self._in_transaction()):
            self.rollback()

    def __enter__(self):
        self.begin()
        return self

    def __exit__(self, exc_type, exc, traceback):
        if exc_type is None:
            self.commit()
        else:
            try:
                self.rollback()
            except Exception:
                # Preserve the exception from the transaction body.
                self._close()


class SteadyDBCursor:
    """A DB-API cursor whose execute and callproc methods can reconnect."""

    def __init__(self, con, *args, **kwargs):
        self._con = con
        self._args, self._kwargs = args, kwargs
        self._cursor = None
        self._closed = False
        self._sizes = {}
        con._run(self._get_cursor, 2)

    def _get_cursor(self):
        if self._closed:
            raise InvalidCursorError('Cursor is closed')
        if self._cursor is None or self._physical is not self._con._con:
            cursor = self._con._con.cursor(*self._args, **self._kwargs)
            try:
                for method, (args, kwargs) in self._sizes.items():
                    getattr(cursor, method)(*args, **kwargs)
            except BaseException:
                close_quietly(cursor)
                raise
            if self._cursor is not None:
                close_quietly(self._cursor)
            self._cursor = cursor
            self._physical = self._con._con
        return self._cursor

    def _current_cursor(self):
        if self._closed:
            raise InvalidCursorError('Cursor is closed')
        return self._cursor

    def _execute(self, method, args, kwargs):
        with self._con._lock:
            self._current_cursor()
            result = self._con._run(lambda: getattr(self._get_cursor(), method)(*args, **kwargs), 4)
            self._con._usage += 1
            return self if result is self._cursor else result

    def execute(self, *args, **kwargs):
        return self._execute('execute', args, kwargs)

    def executemany(self, *args, **kwargs):
        # Iterators can be partially consumed by a driver before an error.
        if len(args) > 1 and iter(args[1]) is args[1]:
            args = (args[0], tuple(args[1])) + args[2:]
        return self._execute('executemany', args, kwargs)

    def callproc(self, *args, **kwargs):
        return self._execute('callproc', args, kwargs)

    def setinputsizes(self, *args, **kwargs):
        result = self._current_cursor().setinputsizes(*args, **kwargs)
        self._sizes['setinputsizes'] = args, kwargs
        return result

    def setoutputsize(self, *args, **kwargs):
        result = self._current_cursor().setoutputsize(*args, **kwargs)
        self._sizes['setoutputsize'] = args, kwargs
        return result

    def close(self):
        if not getattr(self, '_closed', True):
            self._closed = True
            if self._cursor is not None:
                close_quietly(self._cursor)
                self._cursor = None

    def __del__(self):
        self.close()

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        attr = getattr(self._current_cursor(), name)
        if callable(attr):
            def delegated(*args, **kwargs):
                return getattr(self._current_cursor(), name)(*args, **kwargs)
            return delegated
        return attr

    def __setattr__(self, name, value):
        if name.startswith('_'):
            object.__setattr__(self, name, value)
        else:
            setattr(self._current_cursor(), name, value)

    def __iter__(self):
        yield from self._current_cursor()

    def __next__(self):
        return next(self._current_cursor())

    def __enter__(self):
        self._current_cursor()
        return self

    def __exit__(self, *exc):
        self.close()


def connect(creator, maxusage=None, setsession=None, failures=None,
            *options, ping=1, closeable=True, **kwargs):
    """Return a hardened DB-API 2 connection.

    The optional positional controls may be either closeable (a boolean) or
    ping (an integer mask) followed by closeable, then driver arguments.
    """
    args = options
    if options:
        first, *args = options
        if isinstance(first, bool):
            closeable = first
        else:
            ping = first
            if args:
                closeable, *args = args
    return SteadyDBConnection(creator, maxusage, setsession, failures,
                              ping, closeable, *args, **kwargs)


SteadyDB = SteadyDBConnection
