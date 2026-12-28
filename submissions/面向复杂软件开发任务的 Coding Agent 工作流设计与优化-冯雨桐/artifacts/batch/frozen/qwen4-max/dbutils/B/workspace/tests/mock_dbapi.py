"""A mock DB-API 2 module mirroring the pgdb-like behavior in the spec.

Tracks connection validity, open cursors, usage/query counters and a
session command history, as used by the Node examples of the benchmark.
"""

threadsafety = 2
paramstyle = 'qmark'
apilevel = '2.0'


class Error(Exception):
    """Base DB-API error."""


class InterfaceError(Error):
    """Interface error."""


class DatabaseError(Error):
    """Database error."""


class OperationalError(DatabaseError):
    """Operational error (connection loss etc.)."""


class InternalError(DatabaseError):
    """Internal error."""


class ProgrammingError(DatabaseError):
    """Programming error."""


class NotSupportedError(DatabaseError):
    """Not supported error."""


class Connection:
    """Mock DB-API 2 connection."""

    def __init__(self, *args, **kwargs):
        self.__dict__.update(kwargs)
        self.valid = True
        self.open_cursors = 0
        self.num_uses = 0
        self.num_queries = 0
        self.session = []

    def _check(self):
        if not self.valid:
            raise OperationalError('connection is closed')

    def cursor(self):
        self._check()
        self.open_cursors += 1
        return Cursor(self)

    def ping(self):
        """Check whether the connection is still alive (pgdb style)."""
        self._check()

    def close(self):
        self.valid = False

    def begin(self):
        self._check()
        self.session.append('begin')

    def commit(self):
        self._check()
        self.session.append('commit')

    def rollback(self):
        if self.valid:
            self.session.append('rollback')


class Cursor:
    """Mock DB-API 2 cursor."""

    def __init__(self, con):
        self._con = con
        self._closed = False
        self._rows = []
        self.description = None

    def execute(self, sql, params=None):
        con = self._con
        if self._closed:
            raise InterfaceError('cursor is closed')
        con._check()
        words = sql.strip().lower().split()
        if not words:
            return
        command = words[0]
        if command == 'set' and len(words) > 1:
            # session preparation commands are not counted as usage
            con.session.append(words[1])
            return
        con.num_uses += 1
        if command == 'select':
            con.num_queries += 1
            self._rows = [(sql.strip().split()[-1],)]
        elif command in ('begin', 'commit', 'rollback'):
            con.session.append(command)

    def executemany(self, sql, seq):
        for params in seq:
            self.execute(sql, params)

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)

    def close(self):
        if not self._closed:
            self._closed = True
            self._con.open_cursors -= 1


def connect(*args, **kwargs):
    """Create a new mock connection."""
    return Connection(*args, **kwargs)
