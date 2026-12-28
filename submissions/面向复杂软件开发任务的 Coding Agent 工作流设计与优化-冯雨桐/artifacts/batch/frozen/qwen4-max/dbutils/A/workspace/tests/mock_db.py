"""Mock DB-API 2 (pgdb) and classic PyGreSQL (pg) modules for testing.

These mocks emulate the behavior described in the DBUtils benchmark
specification: they track connection validity, open cursors, number of
uses, number of queries and session commands.
"""

import types


def make_pgdb(threadsafety=2):
    """Create a fresh mock DB-API 2 module named pgdb."""
    mod = types.ModuleType('pgdb')

    class Error(Exception):
        """Base error."""

    class InterfaceError(Error):
        """Interface error."""

    class DatabaseError(Error):
        """Database error."""

    class OperationalError(DatabaseError):
        """Operational error."""

    class InternalError(DatabaseError):
        """Internal error."""

    class ProgrammingError(DatabaseError):
        """Programming error."""

    class NotSupportedError(DatabaseError):
        """Not supported error."""

    class Cursor:
        def __init__(self, con):
            self._con = con
            self._rows = []
            self._closed = False
            self.arraysize = 1
            self.description = None
            self.rowcount = -1

        def execute(self, operation, params=None):
            con = self._con
            if not con.valid:
                raise InternalError('connection is closed')
            if getattr(con, 'fail_next', False):
                con.fail_next = False
                raise OperationalError('connection lost')
            op = operation.strip().lower()
            if op.startswith('set '):
                con.session.append(op.split()[1])
            else:
                con.num_uses += 1
                if op.startswith('select '):
                    con.num_queries += 1
                    value = operation.strip()[7:]
                    self._rows = [(value,)]
                    self.rowcount = 1
                    self.description = (('result', None, None, None, None,
                                         None, None),)
                else:
                    self._rows = []

        def executemany(self, operation, seq_of_params):
            for params in seq_of_params:
                self.execute(operation, params)

        def callproc(self, procname, params=None):
            self.execute('select ' + procname)
            return params

        def fetchone(self):
            return self._rows[0] if self._rows else None

        def fetchmany(self, size=None):
            size = size or self.arraysize
            rows, self._rows = self._rows[:size], self._rows[size:]
            return rows

        def fetchall(self):
            rows, self._rows = self._rows, []
            return rows

        def close(self):
            if not self._closed:
                self._closed = True
                self._con.open_cursors -= 1

        def __iter__(self):
            return iter(self._rows)

    class Connection:
        def __init__(self, database=None, user=None, **kwargs):
            self.database = database
            self.user = user
            self.options = kwargs
            self.open_cursors = 0
            self.num_uses = 0
            self.num_queries = 0
            self.num_pings = 0
            self.session = []
            self.valid = True
            self.fail_next = False

        def _check(self):
            if not self.valid:
                raise InternalError('connection is closed')

        def cursor(self):
            self._check()
            self.open_cursors += 1
            return Cursor(self)

        def close(self):
            self._check()
            self.valid = False

        def commit(self):
            self._check()
            self.session.append('commit')

        def rollback(self):
            self._check()
            self.session.append('rollback')

        def begin(self):
            self._check()
            self.session.append('begin')

        def reset(self):
            self._check()
            self.session = []

        def ping(self):
            self.num_pings += 1
            return self.valid

    def connect(*args, **kwargs):
        return Connection(*args, **kwargs)

    mod.Error = Error
    mod.InterfaceError = InterfaceError
    mod.DatabaseError = DatabaseError
    mod.OperationalError = OperationalError
    mod.InternalError = InternalError
    mod.ProgrammingError = ProgrammingError
    mod.NotSupportedError = NotSupportedError
    mod.Connection = Connection
    mod.Cursor = Cursor
    mod.connect = connect
    mod.threadsafety = threadsafety
    return mod


def make_pg():
    """Create a fresh mock classic PyGreSQL module named pg."""
    mod = types.ModuleType('pg')

    class Error(Exception):
        """Base error."""

    class InternalError(Error):
        """Internal error."""

    class ProgrammingError(Error):
        """Programming error."""

    class DB:
        def __init__(self, dbname=None, user=None, **kwargs):
            self.dbname = dbname
            self.user = user
            self.options = kwargs
            self.session = []
            self.num_queries = 0
            self.status = True
            self.valid = True
            self.fail_next = False

        def _check(self):
            if not self.status:
                raise InternalError('connection is closed')

        def query(self, command, *args):
            self._check()
            if self.fail_next:
                self.fail_next = False
                raise InternalError('connection lost')
            op = command.strip().lower()
            if op.startswith('set '):
                self.session.append(op.split()[1])
            elif op in ('begin', 'commit', 'end', 'rollback'):
                self.session.append(op)
            elif op.startswith('select '):
                self.num_queries += 1
                return command.strip()[7:]
            return None

        def begin(self):
            self.query('begin')

        def commit(self):
            self.query('commit')

        def end(self):
            self.query('end')

        def rollback(self):
            self.query('rollback')

        def reset(self):
            self._check()
            self.session = []
            self.num_queries = 0

        def reopen(self):
            self.session = []
            self.num_queries = 0
            self.status = True
            self.valid = True

        def close(self):
            self._check()
            self.status = False
            self.valid = False

        def get_tables(self):
            self._check()
            return ['users']

    mod.Error = Error
    mod.InternalError = InternalError
    mod.ProgrammingError = ProgrammingError
    mod.DB = DB
    return mod
