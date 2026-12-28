"""Hardened connections for the classic PyGreSQL API.

This module is the PostgreSQL counterpart of :mod:`dbutils.steady_db`.
It wraps the classic ``pg.DB`` connection object (not a DB-API 2
connection) and reopens it when necessary.
"""

from threading import RLock

from .steady_db import (
    InvalidConnectionError,
    SteadyDBError,
    _ThreadSafety,
    _session_command_key,
)

try:  # PyGreSQL is an optional dependency.
    import pg as _pg
except ImportError:  # pragma: no cover - depends on the environment
    _pg = None

SteadyPgError = SteadyDBError
pg = _pg
PgConnection = None

__all__ = [
    "InvalidConnectionError",
    "PgConnection",
    "SteadyPg",
    "SteadyPgConnection",
    "SteadyPgError",
    "connect",
    "pg",
]


def _get_pg_module():
    module = globals().get("pg")
    if module is None:
        try:
            import pg as module  # type: ignore
        except ImportError as exc:
            raise ImportError(
                "PyGreSQL is required for the PostgreSQL connection classes"
            ) from exc
        globals()["pg"] = module
    return module


def _pg_connect(*args, **kwargs):
    """Create a classic PyGreSQL connection."""
    connection_class = globals().get("PgConnection")
    if connection_class is not None:
        connect_method = getattr(connection_class, "connect", None)
        if callable(connect_method) and not callable(connection_class):
            return connect_method(*args, **kwargs)
        return connection_class(*args, **kwargs)
    module = _get_pg_module()
    connect_method = getattr(module, "connect", None)
    if callable(connect_method):
        return connect_method(*args, **kwargs)
    db_class = getattr(module, "DB", None)
    if db_class is not None:
        return db_class(*args, **kwargs)
    raise AttributeError("The pg module does not define connect() or DB")


def _raw_valid(db):
    if db is None:
        return False
    try:
        valid = getattr(db, "valid", True)
    except Exception:
        return False
    if callable(valid):
        try:
            valid = valid()
        except Exception:
            return False
    if not valid:
        return False
    try:
        status = getattr(db, "status", True)
    except Exception:
        return False
    if callable(status):
        try:
            status = status()
        except Exception:
            return False
    return bool(status)


class SteadyPgConnection:
    """A hardened connection for the classic PyGreSQL interface."""

    def __init__(
        self,
        maxusage=None,
        setsession=None,
        closeable=True,
        *args,
        **kwargs
    ):
        self._failures = kwargs.pop("failures", None)
        self._ping = kwargs.pop("ping", 1)
        self._maxusage = maxusage
        self._setsession = setsession or ()
        self._setsession_sql = tuple(self._setsession)
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        self._lock = RLock()
        self._db = None
        self._closed = False
        self._usage = 0
        self._num_queries = 0
        self._own_session = []
        with self._lock:
            self._open()

    # -- connection lifecycle ------------------------------------------

    def _apply_setsession(self):
        if not self._setsession_sql or self._db is None:
            return
        query_method = getattr(self._db, "query", None)
        if callable(query_method):
            for sql in self._setsession_sql:
                session = getattr(self._db, "session", None)
                before = len(session) if isinstance(session, list) else None
                query_method(sql)
                if (
                    before is not None
                    and isinstance(session, list)
                    and len(session) == before
                ):
                    session.append(_session_command_key(sql))
                elif before is None:
                    self._own_session.append(_session_command_key(sql))
            return
        cursor_method = getattr(self._db, "cursor", None)
        if callable(cursor_method):
            cursor = cursor_method()
            try:
                for sql in self._setsession_sql:
                    session = getattr(self._db, "session", None)
                    before = (
                        len(session) if isinstance(session, list) else None
                    )
                    cursor.execute(sql)
                    if (
                        before is not None
                        and isinstance(session, list)
                        and len(session) == before
                    ):
                        session.append(_session_command_key(sql))
                    elif before is None:
                        self._own_session.append(_session_command_key(sql))
            finally:
                try:
                    cursor.close()
                except Exception:
                    pass
            return
        raise AttributeError(
            "The PostgreSQL connection cannot execute session commands"
        )

    def _open(self):
        db = _pg_connect(*self._args, **self._kwargs)
        self._db = db
        self._own_session = []
        try:
            self._apply_setsession()
        except Exception:
            try:
                db.close()
            except Exception:
                pass
            self._db = None
            raise
        self._closed = False
        self._usage = 0
        self._num_queries = 0
        return db

    def _close_raw(self):
        db = self._db
        if db is not None:
            try:
                db.close()
            except Exception:
                pass

    def _ensure_connection(self):
        if self._closed or self._db is None or not _raw_valid(self._db):
            self._close_raw()
            self._open()

    def _is_failure(self, exc):
        failures = self._failures
        if failures:
            if isinstance(failures, (tuple, list)):
                if isinstance(exc, tuple(failures)):
                    return True
            elif isinstance(failures, type):
                if isinstance(exc, failures):
                    return True
            elif callable(failures):
                try:
                    if failures(exc):
                        return True
                except Exception:
                    pass
        return not _raw_valid(self._db)

    # -- queries and transactions --------------------------------------

    def query(self, *args, **kwargs):
        """Execute a query using the classic PyGreSQL interface."""
        with self._lock:
            self._ensure_connection()
            self._usage += 1
            if self._maxusage and self._usage >= self._maxusage:
                self._close_raw()
                self._open()
                self._usage = 1
            self._num_queries += 1
            try:
                query_method = getattr(self._db, "query")
                return query_method(*args, **kwargs)
            except BaseException as exc:
                if not self._is_failure(exc):
                    raise
                self._close_raw()
                self._open()
                # The retried operation is the first use of the fresh
                # connection.
                self._usage = 1
                self._num_queries = 1
                return self._db.query(*args, **kwargs)

    def begin(self):
        """Begin a transaction."""
        with self._lock:
            self._ensure_connection()
            begin = getattr(self._db, "begin", None)
            if callable(begin):
                return begin()
            return self._db.query("BEGIN")

    def commit(self):
        """Commit the current transaction."""
        with self._lock:
            self._ensure_connection()
            commit = getattr(self._db, "commit", None)
            if callable(commit):
                return commit()
            end = getattr(self._db, "end", None)
            if callable(end):
                return end()
            return self._db.query("COMMIT")

    def rollback(self):
        """Roll back the current transaction."""
        with self._lock:
            self._ensure_connection()
            rollback = getattr(self._db, "rollback", None)
            if callable(rollback):
                return rollback()
            return self._db.query("ROLLBACK")

    def end(self):
        """End a transaction (committing it)."""
        with self._lock:
            self._ensure_connection()
            end = getattr(self._db, "end", None)
            if callable(end):
                return end()
            return self.commit()

    def reset(self):
        """Reset the connection and reapply session settings."""
        with self._lock:
            self._ensure_connection()
            reset = getattr(self._db, "reset", None)
            if callable(reset):
                result = reset()
            else:
                result = None
            self._apply_setsession()
            self._usage = 0
            self._num_queries = 0
            return result

    def reopen(self):
        """Close the connection and open a fresh one."""
        with self._lock:
            self._close_raw()
            self._open()
            return self

    # -- proxies and state ---------------------------------------------

    @property
    def db(self):
        """The underlying classic PyGreSQL connection."""
        return self._db

    @property
    def _con(self):
        """Alias for the underlying connection for pooled wrappers."""
        return self._db

    @_con.setter
    def _con(self, con):
        self._db = con

    @property
    def session(self):
        """The session command history, when provided by the driver."""
        db = self._db
        if db is not None and hasattr(db, "session"):
            return db.session
        return self._own_session

    @property
    def num_queries(self):
        """Number of queries executed by this wrapper."""
        return self._num_queries

    @property
    def valid(self):
        return not self._closed and _raw_valid(self._db)

    @property
    def closed(self):
        return self._closed

    @property
    def threadsafety(self):
        return _ThreadSafety(getattr(globals().get("pg"), "threadsafety", 2))

    def ping(self):
        try:
            self._ensure_connection()
            ping_method = getattr(self._db, "ping", None)
            if callable(ping_method):
                result = ping_method()
                return result is not False
            return True
        except Exception:
            return False

    def _ping_check(self):
        if self._closed or self._db is None or not _raw_valid(self._db):
            raise InvalidConnectionError("The PostgreSQL connection is invalid")
        ping_method = getattr(self._db, "ping", None)
        if callable(ping_method):
            result = ping_method()
            if result is False:
                raise InvalidConnectionError(
                    "The PostgreSQL connection did not respond"
                )
        return True

    def get_tables(self):
        """Return the list of tables in the current database."""
        with self._lock:
            self._ensure_connection()
            return self._db.get_tables()

    def close(self):
        """Close the connection if it is closeable."""
        if not self._closeable:
            return
        with self._lock:
            if not self._closed:
                self._close_raw()
            self._closed = True
            self._usage = 0
            self._num_queries = 0

    def _close(self):
        with self._lock:
            self._close_raw()
            self._closed = True
            self._usage = 0
            self._num_queries = 0

    def show(self):
        return repr(self._db)

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        db = self.__dict__.get("_db")
        if db is None:
            raise AttributeError(name)
        return getattr(db, name)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            self.commit()
        else:
            try:
                self.rollback()
            except Exception:
                pass
        return False

    def __del__(self):
        try:
            if getattr(self, "_closeable", False) and not getattr(
                self, "_closed", True
            ):
                self._close_raw()
        except Exception:
            pass

    def __repr__(self):
        state = "closed" if self._closed else "open"
        return "<SteadyPgConnection %s at 0x%x>" % (state, id(self))


SteadyPg = SteadyPgConnection


def connect(
    maxusage=None,
    setsession=None,
    closeable=True,
    *args,
    **kwargs
):
    """Create a :class:`SteadyPgConnection`."""
    return SteadyPgConnection(maxusage, setsession, closeable, *args, **kwargs)
