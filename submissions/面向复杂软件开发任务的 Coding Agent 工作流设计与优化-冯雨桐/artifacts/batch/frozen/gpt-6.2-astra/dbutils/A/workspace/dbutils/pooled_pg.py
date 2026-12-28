"""Pool for classic PyGreSQL or a supplied PostgreSQL DB-API driver."""
from .pooled_db import (InvalidConnectionError, PooledDB, PooledDBError,
                        TooManyConnectionsError)
from .steady_pg import SteadyPgConnection, pg_creator

PooledPgError = PooledDBError


class PooledPg(PooledDB):
    def __init__(self, mincached=0, maxcached=0, maxshared=0, maxconnections=0,
                 blocking=False, maxusage=0, setsession=None, reset=True,
                 failures=None, ping=1, *args, creator=None, **kwargs):
        self._pg_driver = creator
        super().__init__(pg_creator(creator), mincached, maxcached, maxshared,
                         maxconnections, blocking, maxusage, setsession, reset,
                         failures, ping, *args, **kwargs)

    def steady_connection(self):
        usage, sql, failures, ping, closeable = self._options
        return SteadyPgConnection(usage, sql, closeable, *self._args,
                                  creator=self._pg_driver, failures=failures,
                                  ping=ping, **self._kwargs)
