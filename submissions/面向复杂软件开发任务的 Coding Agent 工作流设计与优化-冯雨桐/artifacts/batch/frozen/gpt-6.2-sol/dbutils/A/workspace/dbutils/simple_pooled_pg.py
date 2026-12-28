"""A lightweight pool for classic PyGreSQL and PostgreSQL DB-API drivers."""

from .simple_pooled_db import PooledDB, PooledDBConnection
from .steady_pg import _ClassicPgCreator


class PooledPg(PooledDB):
    """Cache classic PyGreSQL connections, or pass creator= for DB-API mode."""

    def __init__(self, maxconnections, *args, creator=None, **kwargs):
        super().__init__(_ClassicPgCreator() if creator is None else creator,
                         maxconnections, *args, **kwargs)


PooledPgConnection = PooledDBConnection
SimplePooledPg = PooledPg
