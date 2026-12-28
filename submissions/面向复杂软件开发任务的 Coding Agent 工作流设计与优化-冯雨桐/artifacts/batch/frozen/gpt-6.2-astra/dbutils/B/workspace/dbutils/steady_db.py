"""Reconnectable DB-API connections and cursors."""

import sys
from contextlib import suppress
from threading import RLock


class SteadyDBError(Exception):
    """Error managing a steady connection."""


def _driver(creator):
    if hasattr(creator, 'connect'):
        return creator
    return getattr(creator, 'dbapi', None) or sys.modules.get(
        getattr(creator, '__module__', ''))


def _discard(resource):
    if resource is not None:
        with suppress(Exception):
            resource.close()


class _Proxy:
    """Expose driver attributes while reserving private state for the wrapper."""

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        return getattr(self._target(), name)

    def __setattr__(self, name, value):
        if name.startswith('_'):
            object.__setattr__(self, name, value)
        else:
            setattr(self._target(), name, value)


class SteadyDBConnection(_Proxy):
    def __init__(self, creator, maxusage=None, setsession=None, failures=None,
                 closeable=True, *args, ping=1, **kwargs):
        self._creator = getattr(creator, 'connect', creator)
        if not callable(self._creator):
            raise TypeError('creator must provide a connection factory')
        self._dbapi = _driver(creator)
        self._args, self._kwargs = args, kwargs
        self._maxusage = maxusage or 0
        self._setsession_sql = tuple(setsession or ())
        self._ping = ping or 0
        self._closeable = closeable
        self._transaction = False
        self._lock = RLock()
        self._con = None
        self._replace()
        if failures is None:
            sources = (self._dbapi, self._con,
                       sys.modules.get(type(self._con).__module__))
            failures = tuple(error for source in sources for error in
                             (getattr(source, name, None) for name in
                              ('OperationalError', 'InterfaceError', 'InternalError'))
                             if isinstance(error, type) and issubclass(error, Exception))
        self._failures = failures if isinstance(failures, type) else tuple(failures)

    def _target(self):
        return self._con

    def dbapi(self):
        return self._dbapi

    def threadsafety(self):
        return getattr(self._dbapi, 'threadsafety', 1)

    def _prepare(self, con):
        if self._setsession_sql:
            cursor = con.cursor()
            try:
                for sql in self._setsession_sql:
                    cursor.execute(sql)
            finally:
                cursor.close()

    def _replace(self):
        fresh = self._creator(*self._args, **self._kwargs)
        try:
            self._prepare(fresh)
        except BaseException:
            _discard(fresh)
            raise
        old, self._con = self._con, fresh
        self._usage = 0
        self._closed = False
        _discard(old)

    def _probe(self):
        ping = getattr(self._con, 'ping', None)
        if ping is None:
            return getattr(self._con, 'valid', True)
        try:
            # Some drivers reconnect inside ping unless explicitly told not to.
            result = ping(False)
        except TypeError:
            result = ping()
        return result is not False

    def _ping_check(self, ping=1, reconnect=True):
        with self._lock:
            if self._closed:
                alive = False
            elif ping and not (self._ping & ping):
                return True
            else:
                try:
                    alive = self._probe()
                except Exception:
                    alive = False
            if not alive and reconnect:
                if self._transaction:
                    raise SteadyDBError('Connection lost during transaction')
                self._replace()
            return alive

    def _ready(self, ping):
        self._ping_check(ping)
        if self._maxusage and self._usage >= self._maxusage and not self._transaction:
            self._replace()

    def _run(self, ping, operation, count=False):
        with self._lock:
            self._ready(ping)
            try:
                result = operation()
            except self._failures:
                if self._transaction:
                    raise
                self._replace()
                result = operation()
            if count:
                self._usage += 1
            return result

    def cursor(self, *args, **kwargs):
        return SteadyDBCursor(self, *args, **kwargs)

    def begin(self, *args, **kwargs):
        with self._lock:
            self._ready(1)
            begin = getattr(self._con, 'begin', None)
            if begin is not None:
                begin(*args, **kwargs)
            self._transaction = True

    def _command(self, method):
        return getattr(self._con, method)()

    def _finish(self, method):
        with self._lock:
            # A driver can leave even an implicit transaction open after failure.
            self._transaction = True
            result = self._command(method)
            self._transaction = False
            return result

    def commit(self):
        return self._finish('commit')

    def rollback(self):
        return self._finish('rollback')

    def _reset(self, force=False):
        if force or self._transaction:
            self.rollback()

    def _close(self):
        with self._lock:
            if not self._closed:
                _discard(self._con)
                self._closed = True
                self._transaction = False
                self._usage = 0

    def close(self):
        if self._closeable:
            self._close()

    def __enter__(self):
        self.begin()
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.commit()
        else:
            self.rollback()


class SteadyDBCursor(_Proxy):
    def __init__(self, con, *args, **kwargs):
        self._con = con
        self._args, self._kwargs = args, kwargs
        self._cursor = None
        self._owner = None
        self._closed = False
        con._run(2, self._bind)

    def _target(self):
        return self._cursor

    def _bind(self):
        if self._owner is not self._con._con:
            fresh = self._con._con.cursor(*self._args, **self._kwargs)
            _discard(self._cursor)
            self._cursor = fresh
            self._owner = self._con._con

    def _execute(self, method, args, kwargs):
        if self._closed:
            raise SteadyDBError('Cursor is closed')

        def call():
            self._bind()
            return getattr(self._cursor, method)(*args, **kwargs)

        result = self._con._run(4, call, count=True)
        return self if result is self._cursor else result

    def execute(self, *args, **kwargs):
        return self._execute('execute', args, kwargs)

    def executemany(self, *args, **kwargs):
        return self._execute('executemany', args, kwargs)

    def callproc(self, *args, **kwargs):
        return self._execute('callproc', args, kwargs)

    def close(self):
        if not self._closed:
            _discard(self._cursor)
            self._closed = True

    def __iter__(self):
        return iter(self._cursor)

    def __next__(self):
        return next(self._cursor)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def connect(creator, maxusage=None, setsession=None, failures=None,
            closeable=True, *args, ping=1, **kwargs):
    return SteadyDBConnection(creator, maxusage, setsession, failures, closeable,
                              *args, ping=ping, **kwargs)


SteadyDB = SteadyDBConnection
