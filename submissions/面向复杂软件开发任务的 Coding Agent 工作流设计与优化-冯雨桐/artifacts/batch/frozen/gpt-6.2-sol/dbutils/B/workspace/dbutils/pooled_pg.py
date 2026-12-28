"""Pool steady PyGreSQL connections."""

from .pooled_db import InvalidConnectionError as InvalidConnectionError
from .pooled_db import NotSupportedError as NotSupportedError
from .pooled_db import PooledDB, PooledDBError
from .pooled_db import TooManyConnectionsError as TooManyConnectionsError
from .steady_pg import SteadyPgConnection, _pg_creator

PooledPgError = PooledDBError


class PooledPg(PooledDB):
    """Pool classic PyGreSQL connections, or pass ``dbapi=True`` for pgdb."""

    def __init__(self, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=0,
                 setsession=None, reset=True, failures=None, ping=1,
                 *args, dbapi=None, **kwargs):
        super().__init__(
            _pg_creator(dbapi), mincached, maxcached, maxshared, maxconnections,
            blocking, maxusage, setsession, reset, failures, ping, *args, **kwargs
        )

    def steady_connection(self):
        return SteadyPgConnection(
            self._maxusage, self._setsession, True, *self._args,
            _factory=self._creator, failures=self._failures, ping=self._ping,
            **self._kwargs
        )
