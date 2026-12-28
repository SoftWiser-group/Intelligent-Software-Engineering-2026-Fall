"""Hardened DB-API 2 connections.

The module implements :class:`SteadyDBConnection`, a transparent wrapper
around a DB-API 2 connection.  The wrapper reopens the underlying
connection when it has been closed or when it has reached its maximum
number of uses.  This makes it possible to keep a database connection
open for a long time, even when the database server is restarted.
"""

from threading import RLock

__all__ = [
    "InvalidConnectionError",
    "SteadyDBConnection",
    "SteadyDBCursor",
    "SteadyDBError",
    "connect",
]


class SteadyDBError(Exception):
    """Generic exception for steady database connections."""


class InvalidConnectionError(SteadyDBError):
    """The database connection is not valid."""


class _ThreadSafety(int):
    """An integer thread-safety level that can also be called."""

    def __call__(self):
        return int(self)


def _creator_callable(creator):
    """Return a callable which creates a new database connection."""
    connect_method = getattr(creator, "connect", None)
    if callable(connect_method):
        return connect_method
    if callable(creator):
        return creator
    raise TypeError("The creator must be a connection factory or a DB-API 2 module")


def _session_command_key(sql):
    """Return a short key for a session command for diagnostics."""
    try:
        parts = sql.strip().split()
    except Exception:
        return str(sql)
    if not parts:
        return ""
    if parts[0].lower() == "set" and len(parts) > 1:
        return parts[1].lower()
    return parts[0].lower()


def _raw_is_valid(con):
    """Best effort check of the validity of a raw connection."""
    if con is None:
        return False
    try:
        if hasattr(con, "valid"):
            valid = getattr(con, "valid")
            if callable(valid):
                valid = valid()
            return bool(valid)
        status = getattr(con, "status", True)
        if callable(status):
            status = status()
        return bool(status)
    except Exception:
        return False


class SteadyDBCursor:
    """A DB-API 2 cursor belonging to a :class:`SteadyDBConnection`.

    Almost all attributes are delegated to the cursor of the underlying
    database connection.  Execution methods are routed through the
    connection wrapper so that connection failures can be handled and
    the connection can be reopened transparently.
    """

    def __init__(self, con, cursor, args=(), kwargs=None):
        self._con = con
        self._cursor = cursor
        self._args = args
        self._kwargs = kwargs or {}
        self._raw_con = con._con
        self._closed = False

    @property
    def connection(self):
        """Return the steady connection owning this cursor."""
        return self._con

    def _check_open(self):
        if self._closed or self._cursor is None:
            raise InvalidConnectionError("The cursor is closed")

    def close(self):
        """Close the cursor."""
        if not self._closed:
            self._closed = True
            cursor = self._cursor
            self._cursor = None
            if cursor is not None:
                try:
                    cursor.close()
                except Exception:
                    pass

    def execute(self, *args, **kwargs):
        """Execute a database operation."""
        return self._con._execute_cursor(self, "execute", args, kwargs)

    def executemany(self, *args, **kwargs):
        """Execute a database operation against all parameter sequences."""
        return self._con._execute_cursor(self, "executemany", args, kwargs)

    def callproc(self, *args, **kwargs):
        """Call a stored database procedure."""
        return self._con._execute_cursor(self, "callproc", args, kwargs)

    def fetchone(self):
        self._check_open()
        return self._cursor.fetchone()

    def fetchmany(self, *args, **kwargs):
        self._check_open()
        return self._cursor.fetchmany(*args, **kwargs)

    def fetchall(self):
        self._check_open()
        return self._cursor.fetchall()

    def setinputsizes(self, *args, **kwargs):
        self._check_open()
        return self._cursor.setinputsizes(*args, **kwargs)

    def setoutputsize(self, *args, **kwargs):
        self._check_open()
        return self._cursor.setoutputsize(*args, **kwargs)

    def __iter__(self):
        self._check_open()
        return self

    def __next__(self):
        self._check_open()
        return next(self._cursor)

    next = __next__

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def __getattr__(self, name):
        # Private attributes are never delegated; doing so would make
        # half-initialized objects very hard to debug.
        if name.startswith("_"):
            raise AttributeError(name)
        cursor = self.__dict__.get("_cursor")
        if cursor is None:
            raise AttributeError(name)
        return getattr(cursor, name)

    def __repr__(self):
        if self._closed:
            return "<SteadyDBCursor closed>"
        return "<SteadyDBCursor %r>" % (self._cursor,)


class SteadyDBConnection:
    """A "hardened" DB-API 2 connection.

    The object is a drop-in replacement for a normal DB-API 2 connection.
    If the underlying connection is closed, lost, or reaches ``maxusage``,
    a new connection is opened automatically.
    """

    def __init__(
        self,
        creator,
        maxusage=None,
        setsession=None,
        failures=None,
        closeable=True,
        *args,
        **kwargs
    ):
        ping = kwargs.pop("ping", 1)
        self._creator = creator
        self._create_connection = _creator_callable(creator)
        self._maxusage = maxusage
        self._setsession = setsession or ()
        self._setsession_sql = tuple(self._setsession)
        self._failures = failures
        self._closeable = closeable
        self._ping = ping
        self._args = args
        self._kwargs = kwargs
        self._lock = RLock()
        self._con = None
        self._closed = False
        self._usage = 0

        with self._lock:
            self._con = self._create()
            self._closed = False
            self._usage = 0

    # -- creation and session handling ---------------------------------

    def _apply_setsession(self):
        """Execute the configured session preparation commands."""
        if not self._setsession_sql or self._con is None:
            return
        cursor = None
        try:
            if hasattr(self._con, "cursor"):
                cursor = self._con.cursor()
                for sql in self._setsession_sql:
                    session = getattr(self._con, "session", None)
                    before = len(session) if isinstance(session, list) else None
                    cursor.execute(sql)
                    if (
                        before is not None
                        and isinstance(session, list)
                        and len(session) == before
                    ):
                        session.append(_session_command_key(sql))
            elif hasattr(self._con, "query"):
                for sql in self._setsession_sql:
                    session = getattr(self._con, "session", None)
                    before = len(session) if isinstance(session, list) else None
                    self._con.query(sql)
                    if (
                        before is not None
                        and isinstance(session, list)
                        and len(session) == before
                    ):
                        session.append(_session_command_key(sql))
            else:
                raise InvalidConnectionError(
                    "The database connection cannot execute session commands"
                )
        finally:
            if cursor is not None:
                try:
                    cursor.close()
                except Exception:
                    pass
            # Session preparation belongs to connection establishment,
            # not to the application's usage statistics.
            for name in ("num_uses", "num_queries"):
                if hasattr(self._con, name):
                    try:
                        setattr(self._con, name, 0)
                    except Exception:
                        pass

    def _create(self):
        con = self._create_connection(*self._args, **self._kwargs)
        self._con = con
        try:
            self._apply_setsession()
        except Exception:
            try:
                con.close()
            except Exception:
                pass
            self._con = None
            raise
        return con

    def _close_raw(self, raw):
        """Close a raw connection without letting errors escape."""
        if raw is None:
            return
        try:
            raw.close()
        except Exception:
            pass

    def _replace_connection(self):
        """Replace the underlying connection with a fresh one."""
        raw = self._con
        self._closed = True
        self._usage = 0
        # A broken connection should never prevent a reconnect attempt.
        self._close_raw(raw)
        self._con = None
        self._con = self._create()
        self._closed = False
        self._usage = 0

    def _connection_is_valid(self):
        if self._closed or self._con is None:
            return False
        return _raw_is_valid(self._con)

    def _ping_check(self, ping=None):
        """Check whether the connection is still alive.

        This method raises :class:`InvalidConnectionError` when the
        connection is known to be invalid.  It does not reopen the
        connection itself.
        """
        with self._lock:
            if self._closed or self._con is None:
                raise InvalidConnectionError("The database connection is closed")
            if not _raw_is_valid(self._con):
                raise InvalidConnectionError("The database connection is invalid")
            if ping is None:
                ping = self._ping
            if ping:
                ping_method = getattr(self._con, "ping", None)
                if callable(ping_method):
                    try:
                        result = ping_method()
                    except Exception as exc:
                        raise InvalidConnectionError(str(exc)) from exc
                    if result is False:
                        raise InvalidConnectionError(
                            "The database connection did not respond to ping"
                        )
            return True

    def _ensure_connection(self, force_ping=False):
        """Make sure that a usable connection is available."""
        if self._closed or self._con is None:
            self._replace_connection()
            return
        if force_ping or not _raw_is_valid(self._con):
            try:
                self._ping_check(ping=1 if force_ping else 0)
            except InvalidConnectionError:
                self._replace_connection()

    # -- cursor handling -----------------------------------------------

    def _register_use(self):
        """Count one use and reopen when the usage limit is reached."""
        self._usage += 1
        if self._maxusage and self._usage >= self._maxusage:
            self._replace_connection()
            self._usage = 1
            return True
        return False

    def _new_cursor(self, cursor):
        """Create a fresh cursor after a reconnect."""
        cursor._cursor = self._con.cursor(*cursor._args, **cursor._kwargs)
        cursor._raw_con = self._con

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
        # A connection marked invalid is treated as a failure as well.
        return not _raw_is_valid(self._con)

    def _execute_cursor(self, cursor, method, args, kwargs):
        """Execute a cursor method with automatic recovery."""
        with self._lock:
            self._ensure_connection(
                force_ping=bool(self._ping & 2)
            )
            if isinstance(cursor, SteadyDBCursor):
                if cursor._closed:
                    raise InvalidConnectionError("The cursor is closed")
                if cursor._raw_con is not self._con or cursor._cursor is None:
                    self._new_cursor(cursor)
            else:
                raise TypeError("Invalid cursor object")

            self._register_use()
            # Replacing the connection during _register_use invalidates
            # the old cursor, so create it again on the new connection.
            if cursor._raw_con is not self._con or cursor._cursor is None:
                self._new_cursor(cursor)
            if self._ping & 4:
                try:
                    self._ping_check()
                except InvalidConnectionError:
                    self._replace_connection()
                    self._new_cursor(cursor)

            try:
                function = getattr(cursor._cursor, method)
                return function(*args, **kwargs)
            except BaseException as exc:
                if not self._is_failure(exc):
                    raise
                # Reopen the connection and retry the operation once.
                self._replace_connection()
                self._new_cursor(cursor)
                return getattr(cursor._cursor, method)(*args, **kwargs)

    def cursor(self, *args, **kwargs):
        """Return a new cursor object."""
        with self._lock:
            self._ensure_connection(force_ping=bool(self._ping & (1 | 2)))
            raw = self._con.cursor(*args, **kwargs)
            return SteadyDBCursor(self, raw, args, kwargs)

    # -- transaction handling ------------------------------------------

    def begin(self):
        """Begin a transaction if the underlying driver supports it."""
        with self._lock:
            self._ensure_connection()
            begin = getattr(self._con, "begin", None)
            if callable(begin):
                return begin()
        return None

    def commit(self):
        """Commit the current transaction."""
        with self._lock:
            self._ensure_connection()
            try:
                return self._con.commit()
            except BaseException as exc:
                if not self._is_failure(exc):
                    raise
                self._replace_connection()
                raise

    def rollback(self):
        """Roll back the current transaction."""
        with self._lock:
            self._ensure_connection()
            try:
                return self._con.rollback()
            except BaseException as exc:
                if not self._is_failure(exc):
                    raise
                self._replace_connection()
                raise

    def end(self):
        """End a transaction (PostgreSQL style) or commit it."""
        with self._lock:
            self._ensure_connection()
            end = getattr(self._con, "end", None)
            if callable(end):
                return end()
            return self._con.commit()

    def reset(self):
        """Reset the connection to a clean transaction state."""
        with self._lock:
            self._ensure_connection()
            reset = getattr(self._con, "reset", None)
            if callable(reset):
                return reset()
            return self._con.rollback()

    # -- connection state ----------------------------------------------

    @property
    def valid(self):
        """Whether the current underlying connection is usable."""
        return self._connection_is_valid()

    @property
    def closed(self):
        """Whether this wrapper is currently closed."""
        return self._closed

    @property
    def threadsafety(self):
        """The thread safety level announced by the underlying driver."""
        return _ThreadSafety(getattr(self._creator, "threadsafety", 2))

    def ping(self):
        """Return ``True`` when the connection responds to a ping."""
        try:
            self._ping_check()
        except InvalidConnectionError:
            return False
        return True

    def close(self):
        """Close the connection if this wrapper is closeable."""
        if not self._closeable:
            return
        with self._lock:
            if self._closed:
                return
            raw = self._con
            self._closed = True
            self._usage = 0
            self._close_raw(raw)

    def _close(self):
        """Close the underlying connection regardless of ``closeable``."""
        with self._lock:
            raw = self._con
            self._closed = True
            self._usage = 0
            self._close_raw(raw)

    def show(self):
        """Return a short description of the underlying connection."""
        return repr(self._con)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        con = self.__dict__.get("_con")
        if con is None:
            raise AttributeError(name)
        return getattr(con, name)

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
            if getattr(self, "_closeable", False):
                raw = getattr(self, "_con", None)
                if raw is not None and not getattr(self, "_closed", True):
                    self._close_raw(raw)
        except Exception:
            pass

    def __repr__(self):
        state = "closed" if self._closed else "open"
        return "<SteadyDBConnection %s at 0x%x>" % (state, id(self))


def connect(
    creator,
    maxusage=None,
    setsession=None,
    failures=None,
    closeable=True,
    *args,
    **kwargs
):
    """Create a :class:`SteadyDBConnection`.

    ``creator`` can either be a DB-API 2 module defining ``connect()``
    or an arbitrary callable returning a DB-API 2 connection.  All
    additional positional and keyword arguments are passed to it.
    """
    return SteadyDBConnection(
        creator, maxusage, setsession, failures, closeable, *args, **kwargs
    )
