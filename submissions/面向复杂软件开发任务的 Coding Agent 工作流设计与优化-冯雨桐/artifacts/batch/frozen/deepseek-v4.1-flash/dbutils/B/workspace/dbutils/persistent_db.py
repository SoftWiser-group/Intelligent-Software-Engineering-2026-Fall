"""PersistentDB - persistent DB-API 2 connections.

This module implements thread-affine database connections.  Each thread gets
its own connection, which is kept open between requests and reused by the
same thread.  The connection is reopened transparently when it is no longer
usable.
"""

import threading

from . import steady_db

__all__ = ["PersistentDBError", "PersistentDB", "local"]

#: The thread-local data factory used by :class:`PersistentDB` by default.
local = threading.local


class PersistentDBError(Exception):
    """General PersistentDB error."""


class PersistentDB:
    """Persistent database connections.

    A single :class:`PersistentDB` instance can be shared by many threads.
    Every thread transparently receives its own connection.
    """

    ver = 0

    def __init__(
        self,
        creator,
        maxusage=None,
        setsession=None,
        failures=None,
        ping=1,
        closeable=False,
        threadlocal=None,
        *args,
        **kwargs
    ):
        """Constructor for persistent DB-API 2 connections."""
        if getattr(creator, "threadsafety", 1) < 1:
            # Imported lazily to avoid a circular import with pooled_db.
            from .pooled_db import NotSupportedError

            raise NotSupportedError("Database module is not thread-safe")
        if maxusage is None or maxusage <= 0:
            maxusage = 0
        self._creator = creator
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._failures = failures
        self._ping = ping
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        factory = threadlocal or local
        self.thread = factory()

    def steady_connection(self):
        """Get a new steady connection, not bound to the current thread."""
        con = steady_db.connect(
            self._creator,
            self._maxusage,
            self._setsession,
            self._failures,
            self._closeable,
            *self._args,
            **self._kwargs
        )
        con._ping = self._ping
        return con

    def connection(self, shareable=False):
        """Get the persistent connection of the current thread."""
        try:
            con = self.thread.connection
        except AttributeError:
            con = self.thread.connection = self.steady_connection()
        else:
            if self._ping & 1:
                try:
                    con._ping_check(1)
                except Exception:
                    con = self.thread.connection = self.steady_connection()
            elif not con._is_valid():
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
        con._pool = None
        con._closeable = True
        con.close()
        try:
            del self.thread.connection
        except AttributeError:
            pass
