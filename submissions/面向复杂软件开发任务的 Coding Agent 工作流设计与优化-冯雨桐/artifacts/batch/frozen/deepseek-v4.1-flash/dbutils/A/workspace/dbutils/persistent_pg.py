"""Persistent PostgreSQL connections using the classic PyGreSQL API."""

from .persistent_db import PersistentDB, PersistentDBError
from .steady_pg import SteadyPgConnection

PersistentPgError = PersistentDBError

__all__ = ["PersistentPg", "PersistentPgError"]


def _pg_creator(*args, **kwargs):
    return SteadyPgConnection(*args, **kwargs)


class PersistentPg(PersistentDB):
    """Generate thread-affine persistent PostgreSQL connections."""

    def __init__(
        self,
        maxusage=None,
        setsession=None,
        closeable=False,
        threadlocal=None,
        *args,
        **kwargs
    ):
        failures = kwargs.pop("failures", None)
        ping = kwargs.pop("ping", 1)
        PersistentDB.__init__(
            self,
            _pg_creator,
            maxusage,
            setsession,
            failures,
            ping,
            closeable,
            threadlocal,
            *args,
            **kwargs
        )

    def steady_connection(self):
        """Return a new stable PostgreSQL connection."""
        return SteadyPgConnection(
            self._maxusage,
            self._setsession,
            self._closeable,
            *self._args,
            failures=self._failures,
            ping=self._ping,
            **self._kwargs
        )

    def dedicated_connection(self):
        return self.steady_connection()
