"""SteadyDB - hardened DB-API 2 connections.

This module implements "steady" database connections.  A steady connection
transparently reopens the underlying database connection when it has been
closed, has become invalid, or has reached its maximum number of uses.

The public API consists of :class:`SteadyDBConnection`,
:class:`SteadyDBCursor` and the :func:`connect` factory function.  The
latter is a drop-in replacement for the ``connect`` function of a DB-API 2
compliant database module.
"""

__all__ = [
    "SteadyDBError",
    "SteadyDBConnection",
    "SteadyDBCursor",
    "connect",
]


class SteadyDBError(Exception):
    """General SteadyDB error."""


def _normalize_failures(failures):
    """Return *failures* as a tuple of exception classes."""
    if not failures:
        return ()
    if isinstance(failures, type) and issubclass(failures, BaseException):
        return (failures,)
    try:
        return tuple(failures)
    except TypeError:
        return (failures,)


def _creator_callable(creator):
    """Return a callable that creates a new database connection."""
    connect = getattr(creator, "connect", None)
    if connect is not None and callable(connect):
        return connect
    return creator


class SteadyDBConnection:
    """A hardened DB-API 2 connection.

    The connection is created immediately.  Whenever it becomes unusable it
    is reopened transparently.  The ``maxusage`` argument limits the number
    of times a connection may be used before it is replaced by a fresh one.
    """

    ver = 0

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
        """Create a hardened connection."""
        if maxusage is None or maxusage <= 0:
            maxusage = 0
        self._creator = _creator_callable(creator)
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._setsession_sql = self._setsession
        self._failures = _normalize_failures(failures)
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        self._con = None
        self._closed = True
        self._usage = 0
        self._begin = None
        self._ping = 0
        self._pool = None
        self._in_pool = False
        self._open()

    # ------------------------------------------------------------------
    # low level connection handling
    # ------------------------------------------------------------------
    def _raw_connection(self):
        return self._con

    @property
    def valid(self):
        """Whether the underlying connection is currently valid."""
        return self._is_valid()

    @valid.setter
    def valid(self, value):
        raw = self._con
        if raw is not None:
            try:
                raw.valid = value
            except Exception:
                pass

    def _is_valid(self):
        """Return whether the underlying connection looks usable."""
        raw = self._con
        if raw is None or self._closed:
            return False
        try:
            valid = getattr(raw, "valid", True)
        except Exception:
            return False
        if callable(valid):
            try:
                valid = valid()
            except Exception:
                return False
        return bool(valid)

    def _init_raw_stats(self, raw):
        """Make sure the statistics attributes used by DBUtils exist."""
        for name, value in (
            ("valid", True),
            ("open_cursors", 0),
            ("num_uses", 0),
            ("num_queries", 0),
            ("session", {}),
        ):
            if not hasattr(raw, name):
                try:
                    setattr(raw, name, value)
                except Exception:
                    pass

    def _record_session_sql(self, sql):
        """Record session state on the underlying connection if possible."""
        raw = self._con
        if raw is None:
            return
        try:
            session = getattr(raw, "session", None)
        except Exception:
            return
        if session is None:
            try:
                raw.session = session = {}
            except Exception:
                return
        if not isinstance(session, dict):
            return
        try:
            words = str(sql).strip().split()
        except Exception:
            return
        if not words:
            return
        command = words[0].lower()
        if command == "set" and len(words) > 1:
            index = 1
            if words[index].lower() in ("session", "local") and len(words) > 2:
                index = 2
            name = words[index].lower().strip("'\"")
            value = " ".join(words[index + 1:])
            if value.lower().startswith("to "):
                value = value[3:]
            elif value.startswith("="):
                value = value[1:].strip()
            session[name] = value
        elif command in ("begin", "start"):
            session["begin"] = True
        elif command in ("commit", "end"):
            session["commit"] = True
        elif command in ("rollback", "abort"):
            session["rollback"] = True

    def _run_setsession(self, raw):
        """Execute the session preparation commands on *raw*."""
        for sql in self._setsession:
            cursor = None
            try:
                if hasattr(raw, "cursor"):
                    cursor = raw.cursor()
                    cursor.execute(sql)
                elif hasattr(raw, "query"):
                    raw.query(sql)
                self._record_session_sql(sql)
            finally:
                if cursor is not None:
                    try:
                        cursor.close()
                    except Exception:
                        pass

    def _reset_raw_stats(self, raw):
        """Reset counters after the session has been prepared."""
        for name in ("open_cursors", "num_uses", "num_queries"):
            try:
                setattr(raw, name, 0)
            except Exception:
                pass

    def _sync_raw_counters(self):
        """Keep the raw use/query counters in sync with the wrapper."""
        raw = self._con
        if raw is None:
            return
        for name in ("num_uses", "num_queries"):
            try:
                setattr(raw, name, self._usage)
            except Exception:
                pass

    def _create_raw_cursor(self, *args, **kwargs):
        """Create a raw cursor and maintain the open cursor counter."""
        raw = self._con
        try:
            before = int(getattr(raw, "open_cursors", 0))
        except Exception:
            before = None
        cursor = raw.cursor(*args, **kwargs)
        if before is not None:
            try:
                after = int(getattr(raw, "open_cursors", before))
            except Exception:
                after = None
            if after is not None and after <= before:
                try:
                    raw.open_cursors = before + 1
                except Exception:
                    pass
        return cursor

    def _close_raw_cursor(self, cursor, raw=None):
        """Close a raw cursor and maintain the open cursor counter."""
        if raw is None:
            raw = self._con
        try:
            before = int(getattr(raw, "open_cursors", 0))
        except Exception:
            before = None
        try:
            cursor.close()
        except Exception:
            pass
        if before is not None and before > 0:
            try:
                after = int(getattr(raw, "open_cursors", before))
            except Exception:
                after = None
            if after is not None and after >= before:
                try:
                    raw.open_cursors = before - 1
                except Exception:
                    pass

    def _open(self):
        """Open a new underlying connection."""
        raw = self._creator(*self._args, **self._kwargs)
        self._con = raw
        self._closed = False
        self._usage = 0
        self._begin = None
        self._setsession_sql = self._setsession
        self._init_raw_stats(raw)
        try:
            if self._setsession:
                self._run_setsession(raw)
            self._reset_raw_stats(raw)
        except Exception:
            self._close_raw()
            raise
        return raw

    def _close_raw(self):
        """Close the underlying connection, ignoring already closed ones."""
        raw = self._con
        if raw is not None and not self._closed:
            self._closed = True
            try:
                raw.close()
            except Exception:
                pass
        if raw is not None:
            try:
                raw.valid = False
            except Exception:
                pass
        self._closed = True
        self._usage = 0
        self._begin = None

    def _reopen(self):
        """Replace the current connection by a fresh one."""
        self._close_raw()
        self._open()

    def _ensure_connection(self):
        """Make sure there is a usable connection and return it."""
        if not self._is_valid():
            self._reopen()
        return self._con

    # ------------------------------------------------------------------
    # failure and ping handling
    # ------------------------------------------------------------------
    def _is_failure(self, exc):
        return bool(self._failures) and isinstance(exc, self._failures)

    def _handle_failure(self, exc):
        """Recover from *exc* when it indicates a broken connection."""
        if self._is_failure(exc):
            self._reopen()
            return True
        if not self._failures and not self._is_valid():
            self._reopen()
            return True
        return False

    def _ping_check(self, ping=1, reconnect=True):
        """Check whether the connection is still alive.

        If it is not, the connection is reopened when *reconnect* is true.
        The return value tells whether the connection is usable.
        """
        if self._is_valid():
            # Most DB-API wrappers expose a ``valid`` flag.  If they do, no
            # active round-trip is necessary for a simple validity check.
            raw = self._con
            if hasattr(raw, "valid"):
                return True
        elif not self._ping & ping:
            if reconnect:
                self._reopen()
                return True
            return False

        raw = self._con
        try:
            if raw is None or not hasattr(raw, "cursor"):
                raise SteadyDBError("Connection is not usable")
            cursor = raw.cursor()
            try:
                cursor.close()
            except Exception:
                pass
            return True
        except Exception:
            if reconnect:
                self._reopen()
                return True
            raise

    def _prepare_for_use(self, ping=0):
        """Prepare the connection before a cursor/query is used.

        Returns true when the connection has been replaced by a fresh one.
        """
        self._ensure_connection()
        if ping and self._ping & ping:
            self._ping_check(ping)
        if self._maxusage and self._usage >= self._maxusage:
            self._reopen()
            return True
        return False

    # ------------------------------------------------------------------
    # public DB-API 2 interface
    # ------------------------------------------------------------------
    def cursor(self, *args, **kwargs):
        """Return a new hardened cursor."""
        self._prepare_for_use(ping=1 | 2)
        try:
            raw_cursor = self._create_raw_cursor(*args, **kwargs)
        except Exception as exc:
            if self._handle_failure(exc):
                raw_cursor = self._create_raw_cursor(*args, **kwargs)
            else:
                raise
        return SteadyDBCursor(self, raw_cursor, args, kwargs)

    def begin(self):
        """Start a transaction."""
        self._ensure_connection()
        result = None
        begin = getattr(self._con, "begin", None)
        if begin is not None:
            result = begin()
        self._begin = True
        self._record_session_sql("begin")
        return result

    def end(self):
        """End a transaction."""
        self._ensure_connection()
        end = getattr(self._con, "end", None)
        if end is not None:
            self._begin = None
            self._record_session_sql("end")
            return end()
        return self.commit()

    def commit(self):
        """Commit the current transaction."""
        self._ensure_connection()
        commit = getattr(self._con, "commit", None)
        if commit is not None:
            commit()
        self._begin = None
        self._record_session_sql("commit")

    def rollback(self):
        """Roll back the current transaction."""
        self._ensure_connection()
        rollback = getattr(self._con, "rollback", None)
        if rollback is not None:
            rollback()
        self._begin = None
        self._record_session_sql("rollback")

    def close(self):
        """Close the connection.

        A pooled connection is returned to its pool instead of being closed.
        When the connection is not closeable, this method is a no-op.
        """
        if self._pool is not None:
            self._pool._cache_connection(self)
            return
        if not self._closeable:
            return
        if not self._closed:
            try:
                self._con.close()
            except Exception:
                pass
            self._closed = True
        self._usage = 0
        self._begin = None

    # ------------------------------------------------------------------
    # convenience and protocol support
    # ------------------------------------------------------------------
    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        con = object.__getattribute__(self, "_con")
        if con is None:
            raise AttributeError(name)
        return getattr(con, name)

    def __enter__(self):
        self._ensure_connection()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        return False

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))


class SteadyDBCursor:
    """A cursor belonging to a :class:`SteadyDBConnection`."""

    ver = 0

    def __init__(self, con, cursor, args=(), kwargs=None):
        """Create a hardened cursor around an existing raw cursor."""
        self._con = con
        self._cursor = cursor
        self._raw = con._con
        self._args = args
        self._kwargs = kwargs or {}
        self._closed = False
        self._setsession_sql = con._setsession_sql

    # ------------------------------------------------------------------
    # cursor internals
    # ------------------------------------------------------------------
    def _replace_cursor(self):
        """Create a fresh raw cursor after the connection was reopened."""
        con = self._con
        old = self._cursor
        if old is not None:
            con._close_raw_cursor(old, self._raw)
        self._raw = con._con
        self._cursor = con._create_raw_cursor(*self._args, **self._kwargs)
        self._setsession_sql = con._setsession_sql
        self._closed = False

    def _execute(self, method, *args, **kwargs):
        if self._closed:
            raise SteadyDBError("Cursor is closed")
        con = self._con
        if con._prepare_for_use(ping=4) or self._raw is not con._con:
            self._replace_cursor()
        try:
            result = getattr(self._cursor, method)(*args, **kwargs)
        except Exception as exc:
            if con._handle_failure(exc):
                self._replace_cursor()
                result = getattr(self._cursor, method)(*args, **kwargs)
            else:
                raise
        con._usage += 1
        con._sync_raw_counters()
        if args:
            con._record_session_sql(args[0])
        return result

    # ------------------------------------------------------------------
    # public cursor interface
    # ------------------------------------------------------------------
    def execute(self, *args, **kwargs):
        """Execute a query."""
        return self._execute("execute", *args, **kwargs)

    def executemany(self, *args, **kwargs):
        """Execute a query with many parameter sets."""
        return self._execute("executemany", *args, **kwargs)

    def callproc(self, *args, **kwargs):
        """Call a stored procedure."""
        return self._execute("callproc", *args, **kwargs)

    def close(self):
        """Close the cursor."""
        if not self._closed:
            self._closed = True
            self._con._close_raw_cursor(self._cursor, self._raw)
            self._raw = None

    @property
    def connection(self):
        """The hardened connection this cursor belongs to."""
        return self._con

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        cursor = object.__getattribute__(self, "_cursor")
        return getattr(cursor, name)

    def __iter__(self):
        return iter(self._cursor)

    def __next__(self):
        return next(self._cursor)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False


def connect(
    creator,
    maxusage=None,
    setsession=None,
    failures=None,
    closeable=True,
    *args,
    **kwargs
):
    """Create a hardened DB-API 2 connection."""
    return SteadyDBConnection(
        creator,
        maxusage,
        setsession,
        failures,
        closeable,
        *args,
        **kwargs
    )
