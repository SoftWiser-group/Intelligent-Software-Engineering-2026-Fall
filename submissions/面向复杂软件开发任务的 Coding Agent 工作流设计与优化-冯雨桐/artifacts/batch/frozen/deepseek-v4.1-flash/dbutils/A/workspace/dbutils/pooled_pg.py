"""Connection pooling for the classic PyGreSQL API."""

from . import steady_pg
from .pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    TooManyConnectionsError,
)
from .steady_pg import SteadyPgConnection

__all__ = [
    "InvalidConnectionError",
    "NotSupportedError",
    "PooledDBError",
    "PooledPg",
    "TooManyConnectionsError",
]


class _PgDBAPI:
    """Small adapter exposing the information PooledDB expects."""

    @property
    def threadsafety(self):
        return getattr(steady_pg.pg, "threadsafety", 1)

    def connect(self, *args, **kwargs):  # pragma: no cover - used as fallback
        return steady_pg._pg_connect(*args, **kwargs)


class PooledPg(PooledDB):
    """A pool of hardened classic PyGreSQL connections."""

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
        PooledDB.__init__(
            self,
            _PgDBAPI(),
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

    def _create_connection(self):
        return SteadyPgConnection(
            self._maxusage,
            self._setsession,
            True,
            *self._args,
            failures=self._failures,
            ping=self._ping,
            **self._kwargs
        )
