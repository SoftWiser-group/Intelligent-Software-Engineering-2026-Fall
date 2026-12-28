"""Thread-affine connections for PyGreSQL."""

from .persistent_db import NotSupportedError as NotSupportedError
from .persistent_db import PersistentDB, PersistentDBError, local as local
from .steady_pg import SteadyPgConnection, _pg_creator

PersistentPgError = PersistentDBError


class PersistentPg(PersistentDB):
    """Keep one classic or DB-API PyGreSQL connection per thread."""

    def __init__(self, maxusage=None, setsession=None, closeable=False,
                 threadlocal=None, *args, dbapi=None, failures=None, ping=1, **kwargs):
        super().__init__(_pg_creator(dbapi), maxusage, setsession, failures,
                         ping, closeable, threadlocal, *args, **kwargs)

    def steady_connection(self):
        return SteadyPgConnection(
            self._maxusage, self._setsession, self._closeable, *self._args,
            _factory=self._creator, failures=self._failures, ping=self._ping,
            **self._kwargs
        )
