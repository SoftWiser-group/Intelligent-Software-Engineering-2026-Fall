"""A lightweight pool for classic or DB-API PyGreSQL connections."""

from .simple_pooled_db import PooledDB
from .steady_pg import _pg_creator


class PooledPg(PooledDB):
    """Cache PyGreSQL connections without modifying their state on return."""

    def __init__(self, maxconnections, *args, dbapi=None, **kwargs):
        super().__init__(_pg_creator(dbapi), maxconnections, *args, **kwargs)


SimplePooledPg = PooledPg
