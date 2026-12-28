"""Stable connections for classic PyGreSQL and PostgreSQL DB-API drivers."""
from importlib import import_module

from ._common import failure_types
from ._pg_cursor import ClassicCursor
from .steady_db import SteadyDBConnection


def pg_creator(creator=None):
    if creator is None:
        creator = import_module('pg')
    return getattr(creator, 'DB', creator)


class SteadyPgConnection(SteadyDBConnection):
    def __init__(self, maxusage=None, setsession=None, closeable=True, *args,
                 creator=None, failures=None, ping=1, **kwargs):
        driver = import_module('pg') if creator is None else creator
        if failures is None and hasattr(driver, 'DB'):
            failures = failure_types(driver, None)
        super().__init__(pg_creator(driver), maxusage, setsession, failures,
                         closeable, *args, ping=ping, **kwargs)

    def _init_session(self, new):
        if hasattr(new, 'query'):
            for sql in self._setsession_sql:
                new.query(sql)
        else:
            super()._init_session(new)

    def _raw_cursor(self, *args, **kwargs):
        if hasattr(self._con, 'cursor'):
            return super()._raw_cursor(*args, **kwargs)
        return ClassicCursor(self._con, *args, **kwargs)

    def _prepare(self, ping):
        if not self._transaction and not self._status_ok():
            self._replace()
        else:
            super()._prepare(ping)

    def _status_ok(self):
        raw = getattr(self._con, 'db', self._con)
        return (raw is not None and bool(getattr(raw, 'status', True))
                and bool(getattr(raw, 'valid', True)))

    def _probe(self):
        return self._status_ok() and super()._probe()

    def reopen(self):
        with self._lock:
            self._replace()
            self._transaction = False

    def reset(self):
        with self._lock:
            reset = getattr(self._con, 'reset', None)
            if self._closed or reset is None:
                self.reopen()
            else:
                try:
                    reset()
                    self._init_session(self._con)
                except Exception:
                    self.reopen()
                self._usage = 0
                self._transaction = False

    def _pg_call(self, method, *args, **kwargs):
        with self._lock:
            self._prepare(4)
            try:
                result = getattr(self._con, method)(*args, **kwargs)
            except Exception as exc:
                if self._transaction or (not self._recoverable(exc) and self._probe()):
                    raise
                self._replace()
                result = getattr(self._con, method)(*args, **kwargs)
            self._usage += 1
            return result

    def query(self, *args, **kwargs):
        if hasattr(self._con, 'query'):
            return self._pg_call('query', *args, **kwargs)
        cursor = self.cursor()
        try:
            cursor.execute(*args, **kwargs)
        except BaseException:
            cursor.close()
            raise
        return cursor

    def get_tables(self, *args, **kwargs):
        if hasattr(self._con, 'get_tables'):
            return self._pg_call('get_tables', *args, **kwargs)
        with self.query('SELECT tablename FROM pg_catalog.pg_tables') as cursor:
            return [row[0] for row in cursor]

    def _command(self, name):
        method = getattr(self._con, name, None)
        if method:
            return method()
        if hasattr(self._con, 'query'):
            return self._con.query(name)

    def begin(self):
        with self._lock:
            self._prepare(1)
            result = self._command('begin')
            self._transaction = True
            return result

    def _finish(self, method):
        with self._lock:
            try:
                return self._command(method)
            finally:
                self._transaction = False

    def end(self):
        if hasattr(self._con, 'query'):
            return self._finish('end')
        return self.commit()


SteadyPg = SteadyPgConnection
connect = SteadyPgConnection
