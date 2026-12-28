"""A bounded pool for classic PostgreSQL connections."""

from .pooled_db import InvalidConnectionError, PooledDB, TooManyConnectionsError
from .steady_pg import _classic, _pg_connect


class PooledPg(PooledDB):
    _connect = staticmethod(_pg_connect)

    def __init__(self, mincached=0, maxcached=0, maxshared=0, maxconnections=0,
                 blocking=False, maxusage=0, setsession=None, reset=True,
                 failures=None, ping=1, *args, **kwargs):
        super().__init__(_classic, mincached, maxcached, maxshared, maxconnections,
                         blocking, maxusage, setsession, reset, failures, ping,
                         *args, **kwargs)
