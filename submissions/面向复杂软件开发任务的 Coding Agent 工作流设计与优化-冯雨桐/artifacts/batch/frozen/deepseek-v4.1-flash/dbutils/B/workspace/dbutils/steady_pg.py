"""SteadyPg - hardened classic PyGreSQL connections.

This module provides a hardened connection for the classic PyGreSQL
interface.  It transparently reopens the connection when it becomes invalid
or when the maximum number of uses has been reached.
"""

__all__ = ["SteadyPgError", "SteadyPgConnection"]


class SteadyPgError(Exception):
    """General SteadyPg error."""


def _load_pg():
    """Return the PyGreSQL module, importing it lazily when necessary."""
    global pg
    if pg is None:
        try:
            import pg as _pg  # type: ignore[name-defined]
        except ImportError:
            raise ImportError("PyGreSQL is not installed") from None
        pg = _pg
    return pg


try:  # PyGreSQL is an optional dependency
    import pg  # type: ignore
except ImportError:
    pg = None


class SteadyPgCursor:
    """A small DB-API style cursor adapter for classic PyGreSQL."""

    ver = 0

    def __init__(self, con, cursor=None):
        self._con = con
        self._cursor = cursor
        self._result = None
        self._rows = []
        self._index = 0
        self._description = None

    def execute(self, sql, *args, **kwargs):
        if self._cursor is not None:
            result = self._cursor.execute(sql, *args, **kwargs)
        else:
            result = self._con.query(sql, *args, **kwargs)
            self._result = result
            if isinstance(result, (list, tuple)):
                self._rows = list(result)
            elif hasattr(result, "fetchall"):
                self._rows = result.fetchall()
            else:
                self._rows = []
            self._index = 0
        return result

    def fetchone(self):
        if self._cursor is not None:
            return self._cursor.fetchone()
        if self._index < len(self._rows):
            row = self._rows[self._index]
            self._index += 1
            return row
        return None

    def fetchmany(self, size=None):
        if self._cursor is not None:
            return self._cursor.fetchmany(size)
        if size is None:
            size = 1
        rows = self._rows[self._index:self._index + size]
        self._index += len(rows)
        return rows

    def fetchall(self):
        if self._cursor is not None:
            return self._cursor.fetchall()
        rows = self._rows[self._index:]
        self._index = len(self._rows)
        return rows

    def close(self):
        if self._cursor is not None:
            try:
                self._cursor.close()
            except Exception:
                pass

    @property
    def description(self):
        if self._cursor is not None:
            return getattr(self._cursor, "description", None)
        return self._description

    @property
    def rowcount(self):
        if self._cursor is not None:
            return getattr(self._cursor, "rowcount", -1)
        return len(self._rows)

    def __iter__(self):
        if self._cursor is not None:
            return iter(self._cursor)
        return iter(self._rows[self._index:])

    def __getattr__(self, name):
        if name.startswith("_") or self._cursor is None:
            raise AttributeError(name)
        return getattr(self._cursor, name)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False


class SteadyPgConnection:
    """A hardened classic PyGreSQL connection."""

    ver = 0

    def __init__(
        self,
        maxusage=None,
        setsession=None,
        closeable=True,
        *args,
        **kwargs
    ):
        """Create a hardened classic PyGreSQL connection."""
        pg_module = _load_pg()
        if maxusage is None or maxusage <= 0:
            maxusage = 0
        self._pg = pg_module
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._setsession_sql = self._setsession
        self._closeable = closeable
        self._args = args
        self._kwargs = kwargs
        self._failures = ()
        self._ping = 0
        self._pool = None
        self._in_pool = False
        self._begin = None
        self._usage = 0
        self.num_queries = 0
        self.session = {}
        self.db = None
        self._open()

    # ------------------------------------------------------------------
    # connection handling
    # ------------------------------------------------------------------
    def _is_valid(self):
        db = self.db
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
        return bool(valid)

    def _record_session(self, sql):
        """Record SET commands in the session dictionary."""
        try:
            words = str(sql).strip().split()
        except Exception:
            return
        if len(words) >= 2 and words[0].lower() == "set":
            name = words[1].lower()
            value = " ".join(words[2:])
            if name.startswith("session"):
                name = name[7:].strip("'\"")
            self.session[name] = value
        elif words:
            command = words[0].lower()
            if command in ("begin", "start"):
                self.session["begin"] = True
            elif command in ("commit", "end"):
                self.session["commit"] = True
            elif command == "rollback":
                self.session["rollback"] = True

    def _open(self):
        db = self._pg.connect(*self._args, **self._kwargs)
        self.db = db
        self._usage = 0
        self.num_queries = 0
        self._begin = None
        self.session = {}
        self._setsession_sql = self._setsession
        try:
            for sql in self._setsession:
                self._query_raw(sql)
                self._record_session(sql)
        except Exception:
            self._close_raw()
            raise
        return db

    def _close_raw(self):
        db = self.db
        if db is not None:
            self.db = None
            try:
                db.close()
            except Exception:
                pass
        self._usage = 0
        self._begin = None

    def _reopen(self):
        self._close_raw()
        self._open()

    def _ensure_connection(self):
        if not self._is_valid():
            self._reopen()
        return self.db

    def _ping_check(self, ping=1, reconnect=True):
        if self._is_valid():
            return True
        if reconnect:
            self._reopen()
            return True
        return False

    def _query_raw(self, sql, *args, **kwargs):
        db = self.db
        if db is None:
            raise SteadyPgError("Connection is closed")
        query = getattr(db, "query", None)
        if query is not None:
            return query(sql, *args, **kwargs)
        cursor = db.cursor(*args, **kwargs)
        try:
            return cursor.execute(sql)
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # public interface
    # ------------------------------------------------------------------
    def query(self, sql, *args, **kwargs):
        """Execute a query."""
        self._ensure_connection()
        if self._maxusage and self._usage >= self._maxusage:
            self._reopen()
        try:
            result = self._query_raw(sql, *args, **kwargs)
        except Exception:
            if not self._is_valid():
                self._reopen()
                result = self._query_raw(sql, *args, **kwargs)
            else:
                raise
        self._usage += 1
        self.num_queries += 1
        self._record_session(sql)
        return result

    def cursor(self, *args, **kwargs):
        """Return a DB-API style cursor."""
        self._ensure_connection()
        if self._maxusage and self._usage >= self._maxusage:
            self._reopen()
        db = self.db
        if hasattr(db, "cursor"):
            raw_cursor = db.cursor(*args, **kwargs)
            return SteadyPgCursor(self, raw_cursor)
        return SteadyPgCursor(self)

    def begin(self):
        """Start a transaction."""
        self._ensure_connection()
        begin = getattr(self.db, "begin", None)
        if begin is not None:
            begin()
        else:
            self.query("begin")
        self._begin = True
        self.session["begin"] = True

    def end(self):
        """End a transaction."""
        self._ensure_connection()
        end = getattr(self.db, "end", None)
        if end is not None:
            end()
        else:
            self.query("end")
        self._begin = None
        self.session["end"] = True

    def commit(self):
        """Commit the current transaction."""
        self._ensure_connection()
        commit = getattr(self.db, "commit", None)
        if commit is not None:
            commit()
        else:
            self.query("commit")
        self._begin = None
        self.session["commit"] = True

    def rollback(self):
        """Roll back the current transaction."""
        self._ensure_connection()
        rollback = getattr(self.db, "rollback", None)
        if rollback is not None:
            rollback()
        else:
            self.query("rollback")
        self._begin = None
        self.session["rollback"] = True

    def reopen(self):
        """Reopen the connection and reset its statistics."""
        self._reopen()

    def reset(self):
        """Reset the connection."""
        self._reopen()

    def close(self):
        """Close the connection.

        Pooled connections are returned to their pool.  If the connection is
        not closeable, this method is a no-op.
        """
        if self._pool is not None:
            self._pool._cache_connection(self)
            return
        if not self._closeable:
            return
        self._close_raw()

    def get_tables(self):
        """Return the list of tables in the database."""
        self._ensure_connection()
        get_tables = getattr(self.db, "get_tables", None)
        if get_tables is not None:
            return get_tables()
        return self.query(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        )

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        db = object.__getattribute__(self, "db")
        if db is None:
            raise AttributeError(name)
        return getattr(db, name)

    def __enter__(self):
        self._ensure_connection()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        return False
