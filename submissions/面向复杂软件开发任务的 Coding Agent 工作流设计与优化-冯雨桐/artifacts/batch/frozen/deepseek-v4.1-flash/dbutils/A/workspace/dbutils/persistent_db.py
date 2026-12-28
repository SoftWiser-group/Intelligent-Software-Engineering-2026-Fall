"""Persistent DB-API 2 connections.

A :class:`PersistentDB` instance keeps one hardened database connection
per thread.  The same thread always receives the same connection, which
is especially useful for application servers that process many short
requests in a pool of worker threads.
"""

from threading import local

from .steady_db import connect

__all__ = ["PersistentDB", "PersistentDBError", "local"]


class PersistentDBError(Exception):
    """Generic exception for persistent database connections."""


class PersistentDB:
    """Generator for persistent, thread-affine DB-API 2 connections."""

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
        self._creator = creator
        self._maxusage = maxusage
        self._setsession = setsession
        self._failures = failures
        self._ping = ping
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        if threadlocal is None:
            self.thread = local()
        elif callable(threadlocal):
            self.thread = threadlocal()
        else:
            self.thread = threadlocal

    def steady_connection(self):
        """Return a new stable, non-persistent connection."""
        return connect(
            self._creator,
            self._maxusage,
            self._setsession,
            self._failures,
            self._closeable,
            *self._args,
            ping=self._ping,
            **self._kwargs
        )

    def dedicated_connection(self):
        """Return a dedicated stable connection.

        A dedicated connection is not stored in the thread-local cache,
        so the caller is responsible for closing it.
        """
        return self.steady_connection()

    def connection(self, shareable=False):
        """Return the persistent connection for the current thread.

        The connection is created on first use in a thread and reused on
        all subsequent calls in the same thread.  A closed or otherwise
        unusable cached connection is replaced transparently.
        """
        con = getattr(self.thread, "connection", None)
        if con is None:
            con = self.steady_connection()
            self.thread.connection = con
        elif getattr(con, "closed", False) or not getattr(con, "valid", True):
            con = self.steady_connection()
            self.thread.connection = con
        # The flag is retained for API compatibility.  Persistent
        # connections are per-thread and can be shared within that
        # thread without any additional bookkeeping.
        if hasattr(con, "_shared"):
            con._shared = bool(shareable)
        return con

    def close(self):
        """Close the connection associated with the current thread."""
        con = getattr(self.thread, "connection", None)
        if con is not None:
            con.close()
            try:
                del self.thread.connection
            except AttributeError:
                pass

    def __repr__(self):
        return "<PersistentDB creator=%r>" % (self._creator,)
