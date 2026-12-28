"""Lightweight classic PostgreSQL connection pool."""

from .simple_pooled_db import PooledDB
from .steady_pg import _classic


class PooledPg(PooledDB):
    def __init__(self, maxconnections, *args, **kwargs):
        super().__init__(_classic, maxconnections, *args, **kwargs)


SimplePooledPg = PooledPg
