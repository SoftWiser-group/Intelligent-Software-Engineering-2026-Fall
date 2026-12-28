"""DB-API connections with session setup, recycling, and bounded retries."""

import sys
from threading import RLock


class SteadyDBError(Exception):
    """Base error for steady connections."""


class InvalidCursorError(SteadyDBError):
    """A cursor was used after it was closed."""


def _driver(source):
    """Find DB-API metadata on a module, callable, or bound factory."""
    for candidate in (
        getattr(source, 'dbapi', None),
        source,
        getattr(source, '__self__', None),
        sys.modules.get(getattr(source, '__module__', '')),
    ):
        if candidate is not None and any(hasattr(candidate, name) for name in (
            'threadsafety', 'OperationalError', 'InterfaceError', 'InternalError'
        )):
            return candidate
    return None


def _threadsafety(source):
    level = getattr(source, 'threadsafety', None)
    if level is None:
        level = getattr(_driver(source), 'threadsafety', None)
    return level() if callable(level) else level


def _close_quietly(resource):
    try:
        resource.close()
    except Exception:
        pass


def connect(creator, maxusage=None, setsession=None, failures=None,
            ping=1, closeable=True, *args, **kwargs):
    """Open a steady connection using a DB-API module or factory."""
    return SteadyDBConnection(
        creator, maxusage, setsession, failures, ping, closeable, *args, **kwargs
    )


class SteadyDBConnection:
    """Keep a DB-API connection usable across physical connection changes.

    A configured failure is retried once outside an explicit transaction.
    Call ``begin()`` before work whose partial execution must never be replayed.
    """

    def __init__(self, creator, maxusage=None, setsession=None, failures=None,
                 ping=1, closeable=True, *args, **kwargs):
        self._creator = creator if callable(creator) else creator.connect
        self._args = args
        self._kwargs = kwargs
        self._dbapi = _driver(creator)
        self._threadsafety = _threadsafety(creator)
        self._maxusage = maxusage or 0
        self._setsession_sql = tuple(setsession or ())
        self._ping = ping or 0
        self._closeable = closeable
        self._lock = RLock()
        self._closed = True
        self._transaction = False
        self._usage = 0
        self._con = self._new_connection()
        self._closed = False
        if self._dbapi is None:
            self._dbapi = _driver(type(self._con))
        if self._threadsafety is None:
            self._threadsafety = _threadsafety(self._con)
        if failures is None:
            failures = tuple(
                error for error in (
                    getattr(self._dbapi, 'OperationalError', None),
                    getattr(self._dbapi, 'InterfaceError', None),
                    getattr(self._dbapi, 'InternalError', None),
                ) if isinstance(error, type) and issubclass(error, Exception)
            )
        elif isinstance(failures, type):
            failures = (failures,)
        else:
            failures = tuple(failures)
        self._failures = failures

    def dbapi(self):
        """Return the driver supplying DB-API metadata when available."""
        return self._dbapi

    def threadsafety(self):
        """Return the driver's DB-API thread safety level."""
        return self._threadsafety

    def _new_connection(self):
        con = self._creator(*self._args, **self._kwargs)
        if self._setsession_sql:
            try:
                cursor = con.cursor()
                try:
                    for sql in self._setsession_sql:
                        cursor.execute(sql)
                finally:
                    cursor.close()
            except BaseException:
                _close_quietly(con)
                raise
        return con

    def _reopen(self):
        con = self._new_connection()
        if not self._closed:
            _close_quietly(self._con)
        self._con = con
        self._closed = False
        self._usage = 0
        self._transaction = False

    def _close(self):
        with self._lock:
            if not self._closed:
                self._closed = True
                self._transaction = False
                _close_quietly(self._con)

    def close(self):
        """Close the physical connection if user-initiated closing is enabled."""
        if self._closeable:
            self._close()

    @staticmethod
    def _call_ping(ping):
        try:
            return ping(False)
        except TypeError:
            return ping()

    def _probe(self, inspect_status):
        if self._closed:
            return False
        try:
            check = getattr(self._con, 'ping', None)
            if callable(check):
                result = self._call_ping(check)
                return result is None or bool(result)
            if inspect_status:
                valid = getattr(self._con, 'valid', None)
                closed = getattr(self._con, 'closed', None)
                if valid is not None or closed is not None:
                    return (valid is None or bool(valid)) and not closed
                # Opening a cursor can detect a closed handle without issuing SQL.
                self._con.cursor().close()
        except Exception:
            return False
        return True

    def _ping_check(self, ping=1, reconnect=True):
        with self._lock:
            if reconnect and (self._transaction or not self._ping & ping):
                return None
            alive = self._probe(inspect_status=not reconnect)
            if not alive and reconnect:
                self._reopen()
                return True
            return alive

    def _prepare(self, ping, recycle=True):
        if self._transaction:
            return
        if self._closed or (recycle and 0 < self._maxusage <= self._usage):
            self._reopen()
        else:
            self._ping_check(ping)

    def _retry(self, operation, ping, count=False, recycle=True):
        with self._lock:
            self._prepare(ping, recycle)
            try:
                result = operation()
            except self._failures:
                if self._transaction:
                    raise
                self._reopen()
                result = operation()
            if count:
                self._usage += 1
            return result

    def cursor(self, *args, **kwargs):
        """Open a cursor that follows the steady connection on its next execution."""
        return SteadyDBCursor(self, *args, **kwargs)

    def _cursor(self, *args, **kwargs):
        return self._retry(lambda: self._con.cursor(*args, **kwargs), 2)

    def begin(self, *args, **kwargs):
        """Mark a transaction, optionally invoking the driver's begin method."""
        def begin():
            method = getattr(self._con, 'begin', None)
            if method is not None:
                return method(*args, **kwargs)
            if args or kwargs:
                raise TypeError('This driver does not accept arguments to begin()')
            return None

        with self._lock:
            result = self._retry(begin, 0)
            self._transaction = True
            return result

    def commit(self, *args, **kwargs):
        """Commit the transaction on the current physical connection."""
        with self._lock:
            result = self._con.commit(*args, **kwargs)
            self._transaction = False
            return result

    def rollback(self, *args, **kwargs):
        """Roll back the transaction on the current physical connection."""
        with self._lock:
            try:
                return self._con.rollback(*args, **kwargs)
            except Exception:
                self._close()
                raise
            finally:
                self._transaction = False

    def _reset(self, force=False):
        if force or self._transaction:
            self.rollback()

    def __enter__(self):
        if not self._transaction:
            self.begin()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            self.commit()
        else:
            try:
                self.rollback()
            except Exception:
                # Preserve the error that caused the rollback.
                pass

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        return getattr(self._con, name)

    def __setattr__(self, name, value):
        if name.startswith('_'):
            object.__setattr__(self, name, value)
        else:
            setattr(self._con, name, value)

    def __del__(self):
        if '_lock' in self.__dict__:
            self._close()


class SteadyDBCursor:
    """DB-API cursor with retryable execute, executemany, and callproc."""

    def __init__(self, con, *args, **kwargs):
        self._con = con
        self._args = args
        self._kwargs = kwargs
        self._cursor = None
        self._closed = False
        self._settings = {}
        with con._lock:
            self._cursor = con._cursor(*args, **kwargs)
            self._physical = con._con

    def close(self):
        if not self._closed:
            self._closed = True
            if self._cursor is not None:
                _close_quietly(self._cursor)

    def _require_open(self):
        if self._closed:
            raise InvalidCursorError('Cursor is closed')

    def _execute(self, name, *args, **kwargs):
        self._require_open()
        con = self._con

        def execute():
            if self._physical is not con._con:
                cursor = con._con.cursor(*self._args, **self._kwargs)
                try:
                    for method, (method_args, method_kwargs) in self._settings.items():
                        getattr(cursor, method)(*method_args, **method_kwargs)
                except BaseException:
                    _close_quietly(cursor)
                    raise
                _close_quietly(self._cursor)
                self._cursor = cursor
                self._physical = con._con
            result = getattr(self._cursor, name)(*args, **kwargs)
            return self if result is self._cursor else result

        return con._retry(execute, 4, count=True)

    def execute(self, *args, **kwargs):
        return self._execute('execute', *args, **kwargs)

    def executemany(self, *args, **kwargs):
        # Materialize a one-shot parameter stream lazily so a retry sees it all.
        if len(args) >= 2 and not self._con._transaction:
            parameters = args[1]
            if hasattr(parameters, '__next__'):
                args = (args[0], list(parameters), *args[2:])
        return self._execute('executemany', *args, **kwargs)

    def callproc(self, *args, **kwargs):
        return self._execute('callproc', *args, **kwargs)

    def fetchone(self):
        self._require_open()
        return self._cursor.fetchone()

    def fetchmany(self, *args, **kwargs):
        self._require_open()
        return self._cursor.fetchmany(*args, **kwargs)

    def fetchall(self):
        self._require_open()
        return self._cursor.fetchall()

    def setinputsizes(self, *args, **kwargs):
        return self._set_size('setinputsizes', args, kwargs)

    def setoutputsize(self, *args, **kwargs):
        return self._set_size('setoutputsize', args, kwargs)

    def _set_size(self, name, args, kwargs):
        self._require_open()
        result = getattr(self._cursor, name)(*args, **kwargs)
        self._settings[name] = (args, kwargs)
        return result

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        self._require_open()
        return getattr(self._cursor, name)

    def __setattr__(self, name, value):
        if name.startswith('_'):
            object.__setattr__(self, name, value)
        else:
            self._require_open()
            setattr(self._cursor, name, value)

    def __iter__(self):
        self._require_open()
        yield from self._cursor

    def __next__(self):
        self._require_open()
        return next(self._cursor)

    def __enter__(self):
        self._require_open()
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        if '_closed' in self.__dict__:
            self.close()


SteadyDB = SteadyDBConnection
