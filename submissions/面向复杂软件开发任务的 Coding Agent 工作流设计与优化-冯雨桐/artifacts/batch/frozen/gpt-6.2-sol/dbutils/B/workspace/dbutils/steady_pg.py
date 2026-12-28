"""Steady connections for the classic PyGreSQL API and its DB-API driver."""

from importlib import import_module

from .steady_db import SteadyDBConnection, SteadyDBError, _close_quietly

SteadyPgError = SteadyDBError


def _pg_creator(dbapi):
    if dbapi is None or dbapi is False:
        driver = import_module('pg')
        classic = True
        factory = getattr(driver, 'DB', None) or driver.connect
    else:
        driver = import_module('pgdb' if dbapi is True else dbapi) if isinstance(
            dbapi, (bool, str)
        ) else dbapi
        classic = False
        factory = driver if callable(driver) else driver.connect

    def creator(*args, **kwargs):
        return factory(*args, **kwargs)

    creator.dbapi = driver
    creator.classic = classic
    creator.threadsafety = getattr(driver, 'threadsafety', 1)
    return creator


class SteadyPgConnection(SteadyDBConnection):
    """Keep a classic ``pg.DB`` connection usable across restarts.

    Pass ``dbapi=True`` for the ``pgdb`` interface or pass a DB-API driver
    directly as ``dbapi``. Remaining arguments go to the underlying driver.
    """

    def __init__(self, maxusage=None, setsession=None, closeable=True, *args,
                 dbapi=None, failures=None, ping=1, _factory=None, **kwargs):
        creator = _factory if _factory is not None else _pg_creator(dbapi)
        self._classic = creator.classic
        super().__init__(creator, maxusage, setsession, failures, ping,
                         closeable, *args, **kwargs)

    @property
    def db(self):
        """Expose the classic driver's low-level connection."""
        return getattr(self._con, 'db', self._con)

    def _new_connection(self):
        if not self._classic:
            return super()._new_connection()
        con = self._creator(*self._args, **self._kwargs)
        try:
            for sql in self._setsession_sql:
                con.query(sql)
        except BaseException:
            _close_quietly(con)
            raise
        return con

    def _probe(self, inspect_status):
        if not self._classic:
            return super()._probe(inspect_status)
        if self._closed:
            return False
        try:
            raw = self.db
            return raw is not None and bool(getattr(raw, 'status', True)) and bool(
                getattr(raw, 'valid', True)
            )
        except Exception:
            return False

    def _prepare(self, ping, recycle=True):
        if self._classic and not self._transaction and not self._probe(True):
            self._reopen()
        else:
            super()._prepare(ping, recycle)

    def query(self, *args, **kwargs):
        """Execute a classic query, or fetch rows through the DB-API route."""
        if self._classic:
            return self._retry(lambda: self._con.query(*args, **kwargs), 4, count=True)
        with self.cursor() as cursor:
            cursor.execute(*args, **kwargs)
            return cursor.fetchall() if cursor.description is not None else None

    def get_tables(self, *args, **kwargs):
        """Return the tables reported by the classic driver."""
        return self._retry(lambda: self._con.get_tables(*args, **kwargs), 4, recycle=False)

    def _classic_statement(self, method, *args, **kwargs):
        action = getattr(self._con, method, None)
        if action is not None:
            return action(*args, **kwargs)
        if args or kwargs:
            raise TypeError('This driver does not accept arguments to ' + method + '()')
        return self._con.query(method)

    def begin(self, *args, **kwargs):
        if not self._classic:
            return super().begin(*args, **kwargs)
        with self._lock:
            result = self._retry(lambda: self._classic_statement('begin', *args, **kwargs), 0)
            self._transaction = True
            return result

    def commit(self, *args, **kwargs):
        if not self._classic:
            return super().commit(*args, **kwargs)
        return self._finish('commit', *args, **kwargs)

    def rollback(self, *args, **kwargs):
        if not self._classic:
            return super().rollback(*args, **kwargs)
        return self._finish('rollback', *args, **kwargs)

    def end(self, *args, **kwargs):
        """End the transaction, committing its changes."""
        if self._classic:
            return self._finish('end', *args, **kwargs)
        return self.commit(*args, **kwargs)

    def _finish(self, method, *args, **kwargs):
        with self._lock:
            try:
                result = self._classic_statement(method, *args, **kwargs)
            except Exception:
                if method == 'rollback':
                    self._close()
                raise
            self._transaction = False
            return result

    def reopen(self):
        """Replace the physical connection and reapply the session commands."""
        with self._lock:
            self._reopen()

    def reset(self):
        """Start a new physical session with the configured session settings."""
        self.reopen()


SteadyPg = SteadyPgConnection
connect = SteadyPgConnection
