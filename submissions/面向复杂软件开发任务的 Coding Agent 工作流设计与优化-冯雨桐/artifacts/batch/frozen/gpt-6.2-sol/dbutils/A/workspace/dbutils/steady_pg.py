"""Hardened connections for classic PyGreSQL and its DB-API driver."""

from importlib import import_module

from ._common import close_quietly
from .steady_db import SteadyDBConnection, SteadyDBError

pg = None


def _pg_module():
    if pg is not None:
        return pg
    try:
        return import_module('pg')
    except ModuleNotFoundError as error:
        if error.name != 'pg':
            raise
        raise ImportError('Install DBUtils[postgresql] to use classic PyGreSQL') from error


class _ClassicPgCreator:
    def dbapi(self):
        return _pg_module()

    @property
    def threadsafety(self):
        return getattr(self.dbapi(), 'threadsafety', 1)

    def connect(self, *args, **kwargs):
        driver = self.dbapi()
        factory = getattr(driver, 'DB', None) or driver.connect
        return factory(*args, **kwargs)


class SteadyPgConnection(SteadyDBConnection):
    """Open a PyGreSQL connection with usage limits and failover."""

    _database_methods = frozenset((
        'get', 'insert', 'update', 'delete', 'upsert', 'clear', 'truncate',
        'get_tables', 'get_relations', 'get_databases', 'get_attnames',
        'get_as_list', 'get_as_dict', 'pkey', 'has_table_privilege',
        'query_formatted', 'inserttable', 'get_parameter', 'set_parameter',
        'get_cast_hook', 'set_cast_hook', 'getnotify', 'notification_handler',
    ))

    def __init__(self, maxusage=None, setsession=None, closeable=True, *args,
                 creator=None, failures=None, ping=1, **kwargs):
        self._classic = creator is None
        if self._classic:
            creator = _ClassicPgCreator()
        super().__init__(creator, maxusage, setsession, failures, ping,
                         closeable, *args, **kwargs)

    def _create(self):
        if not self._classic:
            return super()._create()
        con = self._connect(*self._args, **self._kwargs)
        try:
            for sql in self._setsession_sql:
                con.query(sql)
        except BaseException:
            close_quietly(con)
            raise
        return con

    @property
    def db(self):
        """Expose the underlying PyGreSQL connection handle."""
        return self._con.db if self._classic else self._con

    def _status(self):
        if self._closed:
            return False
        raw = getattr(self._con, 'db', self._con)
        return bool(getattr(raw, 'status', getattr(raw, 'valid', True)))

    def _ping_check(self, ping=1, reconnect=True):
        if not self._classic:
            return super()._ping_check(ping, reconnect)
        with self._lock:
            if not self._ping & ping or self._in_transaction():
                return None
            if self._status():
                return True
            if reconnect:
                try:
                    self._replace()
                except Exception:
                    return False
                return True
            return False

    def _prepare(self, ping):
        if self._classic and not self._in_transaction() and not self._status():
            self._replace()
        else:
            super()._prepare(ping)

    def reopen(self):
        """Open a new physical connection and rerun session commands."""
        with self._lock:
            self._replace()

    def reset(self):
        """Reset the connection, clearing its use count and preparing its session."""
        self.reopen()

    def _operation(self, name, *args, **kwargs):
        with self._lock:
            result = self._run(lambda: getattr(self._con, name)(*args, **kwargs), 4)
            self._usage += 1
            return result

    def query(self, *args, **kwargs):
        """Run a classic PyGreSQL query, or return an executed DB-API cursor."""
        if self._classic:
            return self._operation('query', *args, **kwargs)
        cursor = self.cursor()
        try:
            cursor.execute(*args, **kwargs)
        except BaseException:
            cursor.close()
            raise
        return cursor

    def __getattr__(self, name):
        attr = super().__getattr__(name)
        if self._classic and name in self._database_methods and callable(attr):
            def operation(*args, **kwargs):
                return self._operation(name, *args, **kwargs)
            return operation
        return attr

    def begin(self, *args, **kwargs):
        if not self._classic:
            return super().begin(*args, **kwargs)

        def begin():
            method = getattr(self._con, 'begin', None)
            if method is not None:
                return method(*args, **kwargs)
            return self._con.query('begin', *args, **kwargs)

        with self._lock:
            result = self._run(begin, 0)
            self._transaction = True
            return result

    def _finish(self, method):
        if not self._classic:
            return super()._finish(method)
        with self._lock:
            try:
                aliases = {'commit': 'end', 'rollback': 'abort'}
                finish = getattr(self._con, method, None) or getattr(self._con, aliases[method], None)
                return finish() if finish else self._con.query(method)
            finally:
                self._transaction = False

    def end(self):
        return self.commit()

    def abort(self):
        return self.rollback()


def connect(maxusage=None, setsession=None, closeable=True, *args, **kwargs):
    """Create a hardened PostgreSQL connection."""
    return SteadyPgConnection(maxusage, setsession, closeable, *args, **kwargs)


SteadyPg = SteadyPgConnection
SteadyPgError = SteadyDBError
