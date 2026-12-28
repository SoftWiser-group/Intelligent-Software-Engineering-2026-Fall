"""SimplePooledPg - a simple pool for classic PyGreSQL connections."""

from . import simple_pooled_db
from . import steady_pg

pg = steady_pg.pg

__all__ = ["PooledPg"]


class PooledPg(simple_pooled_db.PooledDB):
    """A simple pool of classic PyGreSQL connections."""

    ver = 0

    def __init__(self, maxconnections, *args, **kwargs):
        """Constructor for a simple classic PyGreSQL connection pool."""
        pg_module = pg if pg is not None else steady_pg._load_pg()
        if steady_pg.pg is None:
            steady_pg.pg = pg_module
        simple_pooled_db.PooledDB.__init__(
            self, pg_module, maxconnections, *args, **kwargs
        )
