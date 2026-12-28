"""Lightweight bounded pool for PostgreSQL connections."""
from ._pg_cursor import ClassicCursor
from .simple_pooled_db import PooledDB, PooledDBConnection
from .steady_pg import pg_creator


class PooledPgConnection(PooledDBConnection):
    def __getattr__(self, name):
        try:
            return super().__getattr__(name)
        except AttributeError:
            con = self._target()
            if name == 'cursor' and hasattr(con, 'query'):
                return lambda: ClassicCursor(con)
            if name in ('begin', 'end', 'commit', 'rollback') and hasattr(con, 'query'):
                return lambda: con.query(name)
            raise


class PooledPg(PooledDB):
    _lease_class = PooledPgConnection

    def __init__(self, maxconnections, *args, creator=None, **kwargs):
        super().__init__(pg_creator(creator), maxconnections, *args, **kwargs)


SimplePooledPg = PooledPg
