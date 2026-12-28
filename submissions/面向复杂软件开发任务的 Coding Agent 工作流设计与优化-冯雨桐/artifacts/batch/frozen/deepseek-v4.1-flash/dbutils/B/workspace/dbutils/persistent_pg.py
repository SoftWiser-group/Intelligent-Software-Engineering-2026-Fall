"""PersistentPg - persistent classic PyGreSQL connections.

Provides thread-affine persistent connections for the classic PyGreSQL
interface.
"""

from . import steady_pg
from .persistent_db import local

pg = steady_pg.pg

__all__ = ["PersistentPg"]


class PersistentPg:
    """Persistent classic PyGreSQL connections."""

    ver = 0

    def __init__(
        self,
        maxusage=None,
        setsession=None,
        closeable=False,
        threadlocal=None,
        *args,
        **kwargs
    ):
        """Constructor for persistent classic PyGreSQL connections."""
        pg_module = pg if pg is not None else steady_pg._load_pg()
        if steady_pg.pg is None:
            steady_pg.pg = pg_module
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        factory = threadlocal or local
        self.thread = factory()

    def steady_connection(self):
        """Get a new steady classic PyGreSQL connection."""
        return steady_pg.SteadyPgConnection(
            self._maxusage,
            self._setsession,
            self._closeable,
            *self._args,
            **self._kwargs
        )

    def connection(self, shareable=False):
        """Get the persistent connection of the current thread."""
        try:
            con = self.thread.connection
        except AttributeError:
            con = self.thread.connection = self.steady_connection()
        else:
            if not con._is_valid():
                con._reopen()
        return con

    def dedicated_connection(self):
        """Get a dedicated connection not bound to the current thread."""
        return self.steady_connection()

    def close(self):
        """Close the current thread's persistent connection."""
        try:
            con = self.thread.connection
        except AttributeError:
            return
        con._closeable = True
        con.close()
        try:
            del self.thread.connection
        except AttributeError:
            pass
