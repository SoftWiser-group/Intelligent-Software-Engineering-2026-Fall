"""Connection pooling for classic PyGreSQL and PostgreSQL DB-API drivers."""

from ._common import driver_threadsafety
from .pooled_db import (
    InvalidConnectionError, NotSupportedError, PooledDB, PooledDBError,
    PooledDedicatedDBConnection, PooledSharedDBConnection, SharedDBConnection,
    TooManyConnectionsError,
)
from .steady_pg import SteadyPgConnection, _ClassicPgCreator

__all__ = ['InvalidConnectionError', 'NotSupportedError', 'PooledPg',
           'PooledPgConnection', 'PooledPgError', 'PooledSharedPgConnection',
           'SharedPgConnection', 'TooManyConnectionsError']


class PooledPg(PooledDB):
    """Pool classic PyGreSQL connections, or pass creator= for DB-API mode."""

    def __init__(self, mincached=0, maxcached=0, maxshared=0, maxconnections=0,
                 blocking=False, maxusage=0, setsession=None, reset=True,
                 failures=None, ping=1, *args, creator=None, **kwargs):
        self._pg_creator = creator
        super().__init__(creator if creator is not None else _ClassicPgCreator(),
                         mincached, maxcached, maxshared, maxconnections, blocking,
                         maxusage, setsession, reset, failures, ping, *args, **kwargs)

    def steady_connection(self):
        con = SteadyPgConnection(self._maxusage, self._setsession, False, *self._args,
                                 creator=self._pg_creator, failures=self._failures,
                                 ping=self._ping, **self._kwargs)
        if driver_threadsafety(self._creator, con._con) == 0:
            con._close()
            raise NotSupportedError('Database module is not thread-safe')
        return con


PooledPgError = PooledDBError
PooledPgConnection = PooledDedicatedDBConnection
PooledSharedPgConnection = PooledSharedDBConnection
SharedPgConnection = SharedDBConnection
