"""Persistent PostgreSQL connections for each thread."""

from ._common import driver_threadsafety
from .persistent_db import NotSupportedError, PersistentDB, PersistentDBError, local
from .steady_pg import SteadyPgConnection, _ClassicPgCreator

__all__ = ['NotSupportedError', 'PersistentPg', 'PersistentPgError', 'local']


class PersistentPg(PersistentDB):
    """Reuse a classic PyGreSQL connection per thread, or pass creator= for DB-API."""

    def __init__(self, maxusage=None, setsession=None, closeable=False,
                 threadlocal=None, *args, creator=None, failures=None, ping=1, **kwargs):
        self._pg_creator = creator
        super().__init__(creator if creator is not None else _ClassicPgCreator(),
                         maxusage, setsession, failures, ping, closeable,
                         threadlocal, *args, **kwargs)

    def steady_connection(self):
        con = SteadyPgConnection(self._maxusage, self._setsession, self._closeable,
                                 *self._args, creator=self._pg_creator,
                                 failures=self._failures, ping=self._ping, **self._kwargs)
        if driver_threadsafety(self._creator, con._con) == 0:
            con._close()
            raise NotSupportedError('Database module is not thread-safe')
        return con


PersistentPgError = PersistentDBError
