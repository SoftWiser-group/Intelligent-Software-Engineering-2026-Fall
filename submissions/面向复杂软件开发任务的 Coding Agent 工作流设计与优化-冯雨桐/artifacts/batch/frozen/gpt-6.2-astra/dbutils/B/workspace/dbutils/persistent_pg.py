"""Thread-affine classic PostgreSQL connections."""

from .persistent_db import PersistentDB, local
from .steady_pg import _classic, _pg_connect


class PersistentPg(PersistentDB):
    _connect = staticmethod(_pg_connect)

    def __init__(self, maxusage=None, setsession=None, closeable=False,
                 threadlocal=None, *args, **kwargs):
        super().__init__(_classic, maxusage, setsession, None, 7, closeable,
                         threadlocal, *args, **kwargs)
