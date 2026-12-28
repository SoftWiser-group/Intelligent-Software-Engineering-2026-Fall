"""One steady PostgreSQL session per thread."""
from threading import local

from .persistent_db import PersistentDB
from .steady_pg import SteadyPgConnection


class PersistentPg(PersistentDB):
    def __init__(self, maxusage=None, setsession=None, closeable=False,
                 threadlocal=None, *args, **kwargs):
        self._options = (maxusage, tuple(setsession or ()), closeable)
        self._args, self._kwargs = args, kwargs
        self.thread = (threadlocal or local)()

    def steady_connection(self):
        return SteadyPgConnection(*self._options, *self._args, **self._kwargs)
