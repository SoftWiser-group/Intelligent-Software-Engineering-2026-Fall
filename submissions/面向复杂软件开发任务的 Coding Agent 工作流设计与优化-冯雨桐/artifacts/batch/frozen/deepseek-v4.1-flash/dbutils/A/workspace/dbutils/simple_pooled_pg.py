"""A simple connection pool for the classic PyGreSQL API."""

from . import steady_pg
from .simple_pooled_db import PooledDB as _SimplePooledDB

__all__ = ["PooledPg"]


class _PgAPI:
    def connect(self, *args, **kwargs):
        return steady_pg._pg_connect(*args, **kwargs)


class PooledPg(_SimplePooledDB):
    """A lightweight pool of classic PyGreSQL connections."""

    def __init__(self, maxconnections, *args, **kwargs):
        _SimplePooledDB.__init__(
            self, _PgAPI(), maxconnections, *args, **kwargs
        )


# Kept as a convenience alias; the class in this module is PooledPg.
PooledDB = PooledPg
