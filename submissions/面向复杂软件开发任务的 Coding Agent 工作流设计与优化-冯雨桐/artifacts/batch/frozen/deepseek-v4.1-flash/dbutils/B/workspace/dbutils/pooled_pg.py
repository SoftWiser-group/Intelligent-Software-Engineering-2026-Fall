"""PooledPg - pooling for classic PyGreSQL connections."""

from . import pooled_db
from . import steady_pg
from .pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDBError,
    SharedDBConnection,
    TooManyConnectionsError,
)

pg = steady_pg.pg

__all__ = [
    "PooledDBError",
    "NotSupportedError",
    "InvalidConnectionError",
    "TooManyConnectionsError",
    "SharedDBConnection",
    "PooledPg",
]


class PooledPg(pooled_db.PooledDB):
    """Pool of classic PyGreSQL connections."""

    ver = 0

    def __init__(
        self,
        mincached=0,
        maxcached=0,
        maxshared=0,
        maxconnections=0,
        blocking=False,
        maxusage=0,
        setsession=None,
        reset=True,
        failures=None,
        ping=1,
        *args,
        **kwargs
    ):
        """Constructor for a pool of classic PyGreSQL connections."""
        pg_module = pg if pg is not None else steady_pg._load_pg()
        if steady_pg.pg is None:
            steady_pg.pg = pg_module
        pooled_db.PooledDB.__init__(
            self,
            pg_module.connect,
            mincached,
            maxcached,
            maxshared,
            maxconnections,
            blocking,
            maxusage,
            setsession,
            reset,
            failures,
            ping,
            *args,
            **kwargs
        )

    def _create_steady_connection(self):
        con = steady_pg.SteadyPgConnection(
            self._maxusage,
            self._setsession,
            True,
            *self._args,
            **self._kwargs
        )
        con._failures = self._failures
        return con
