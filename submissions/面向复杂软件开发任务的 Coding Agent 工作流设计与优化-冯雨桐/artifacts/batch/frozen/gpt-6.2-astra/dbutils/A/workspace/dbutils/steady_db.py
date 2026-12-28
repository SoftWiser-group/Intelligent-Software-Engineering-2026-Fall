"""Stable DB-API connections with session initialization and bounded failover."""
from threading import RLock

from ._common import ForwardAttributes, discard, driver_info, failure_types, limit


class SteadyDBError(Exception):
    """Error raised by the steady connection wrapper."""


class SteadyDBConnection(ForwardAttributes):
    def __init__(self, creator, maxusage=None, setsession=None, failures=None,
                 closeable=True, *args, ping=1, **kwargs):
        self._creator, self._dbapi, self._threadsafety = driver_info(creator)
        self._maxusage = limit(maxusage, 'maxusage')
        self._setsession_sql = tuple(setsession or ())
        self._failures = failure_types(self._dbapi, failures)
        self._ping = ping or 0
        self._closeable = closeable
        self._args, self._kwargs = args, kwargs
        self._lock = RLock()
        self._con = None
        self._transaction = False
        self._replace()
        if failures is None and not self._failures:
            self._failures = failure_types(self._con, None)

    def _target(self):
        return self._con

    def dbapi(self):
        return self._dbapi

    def threadsafety(self):
        return self._threadsafety

    def _replace(self):
        new = self._creator(*self._args, **self._kwargs)
        try:
            self._init_session(new)
        except BaseException:
            discard(new)
            raise
        old, self._con = self._con, new
        self._usage = 0
        self._closed = False
        discard(old)

    def _init_session(self, new):
        if self._setsession_sql:
            cursor = new.cursor()
            try:
                for sql in self._setsession_sql:
                    cursor.execute(sql)
            finally:
                cursor.close()

    def _probe(self):
        if self._closed or not getattr(self._con, 'valid', True):
            return False
        ping = getattr(self._con, 'ping', None)
        if ping is None:
            return True
        try:
            try:
                result = ping(False)
            except TypeError:
                result = ping()
            return result is None or bool(result)
        except Exception:
            return False

    def _ping_check(self, ping=1, reconnect=True):
        with self._lock:
            if ping and not self._ping & ping:
                return None
            alive = self._probe()
            if reconnect and not alive and not self._transaction:
                self._replace()
            return alive

    def _prepare(self, ping):
        if self._transaction:
            return
        exhausted = self._maxusage and self._usage >= self._maxusage
        if self._closed or exhausted or not getattr(self._con, 'valid', True):
            self._replace()
        else:
            self._ping_check(ping)

    def _recoverable(self, exc):
        if isinstance(exc, self._failures):
            return True
        # SQLite reports an externally closed handle as a ProgrammingError.
        return (getattr(self._dbapi, '__name__', '') in ('sqlite3', 'sqlite3.dbapi2')
                and isinstance(exc, self._dbapi.ProgrammingError)
                and 'closed database' in str(exc).lower())

    def _raw_cursor(self, *args, **kwargs):
        return self._con.cursor(*args, **kwargs)

    def _cursor(self, *args, **kwargs):
        with self._lock:
            self._prepare(2)
            try:
                return self._raw_cursor(*args, **kwargs)
            except Exception as exc:
                if self._transaction or not self._recoverable(exc):
                    raise
                self._replace()
                return self._raw_cursor(*args, **kwargs)

    def cursor(self, *args, **kwargs):
        return SteadyDBCursor(self, *args, **kwargs)

    def begin(self, *args, **kwargs):
        with self._lock:
            self._prepare(1)
            begin = getattr(self._con, 'begin', None)
            if begin:
                begin(*args, **kwargs)
            self._transaction = True

    def _finish(self, method):
        with self._lock:
            try:
                return getattr(self._con, method)()
            finally:
                self._transaction = False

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
                discard(self._con)
            self._closed = True
            self._transaction = False

    def close(self):
        if self._closeable:
            self._close()

    def __del__(self):
        if getattr(self, '_con', None) is not None:
            self._close()

    def __enter__(self):
        self.begin()
        return self

    def __exit__(self, kind, value, tb):
        if kind is None:
            self.commit()
        else:
            self.rollback()


class SteadyDBCursor(ForwardAttributes):
    """Bind a logical cursor to the current generation of its connection."""

    def __init__(self, con, *args, **kwargs):
        self._con = con
        self._args, self._kwargs = args, kwargs
        with con._lock:
            self._cursor = con._cursor(*args, **kwargs)
            self._owner = con._con
        self._closed = False

    def _target(self):
        return self._cursor

    def _bind(self):
        cursor = self._con._raw_cursor(*self._args, **self._kwargs)
        discard(self._cursor)
        self._cursor = cursor
        self._owner = self._con._con

    def _run(self, name, *args, **kwargs):
        con = self._con
        with con._lock:
            if self._closed:
                raise SteadyDBError('Cursor has been closed')
            con._prepare(4)
            try:
                if self._owner is not con._con:
                    self._bind()
                result = getattr(self._cursor, name)(*args, **kwargs)
            except Exception as exc:
                if con._transaction or not con._recoverable(exc):
                    raise
                con._replace()
                self._bind()
                result = getattr(self._cursor, name)(*args, **kwargs)
            con._usage += 1
            return self if result is self._cursor else result

    def execute(self, *args, **kwargs):
        return self._run('execute', *args, **kwargs)

    def executemany(self, *args, **kwargs):
        return self._run('executemany', *args, **kwargs)

    def callproc(self, *args, **kwargs):
        return self._run('callproc', *args, **kwargs)

    def close(self):
        if not self._closed:
            self._closed = True
            discard(self._cursor)
            self._lease = None

    def __iter__(self):
        return iter(self._cursor)

    def __next__(self):
        return next(self._cursor)

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()

    def __del__(self):
        if getattr(self, '_closed', True) is False:
            self.close()


def connect(creator, maxusage=None, setsession=None, failures=None,
            closeable=True, *args, ping=1, **kwargs):
    return SteadyDBConnection(creator, maxusage, setsession, failures,
                              closeable, *args, ping=ping, **kwargs)


SteadyDB = SteadyDBConnection
