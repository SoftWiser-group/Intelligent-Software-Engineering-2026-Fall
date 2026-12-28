"""Driver doubles used to exercise failures and connection replacement offline."""

from types import SimpleNamespace

import pytest


class OperationalError(Exception):
    pass


class Cursor:
    def __init__(self, con):
        self.con = con
        self.closed = False
        self.result = None
        con.open_cursors += 1

    def execute(self, sql, parameters=None):
        self.con.check()
        if self.closed:
            raise RuntimeError('closed cursor')
        if sql.startswith('set '):
            self.con.session.append(sql.split()[1])
        else:
            self.con.num_uses += 1
            self.con.num_queries += 1
            self.result = tuple(parameters) if parameters else (sql,)
        return self

    def fetchone(self):
        return self.result

    def close(self):
        if not self.closed:
            self.closed = True
            self.con.open_cursors -= 1


class RawConnection:
    def __init__(self, database='db'):
        self.database = database
        self.valid = True
        self.open_cursors = 0
        self.num_uses = self.num_queries = self.pings = 0
        self.session = []

    def check(self):
        if not self.valid:
            raise OperationalError('connection lost')

    def ping(self, reconnect=False):
        assert not reconnect
        self.pings += 1
        return self.valid

    def cursor(self):
        self.check()
        return Cursor(self)

    def begin(self):
        self.check()
        self.session.append('begin')

    def commit(self):
        self.check()
        self.session.append('commit')

    def rollback(self):
        self.check()
        self.session.append('rollback')

    def close(self):
        self.valid = False


@pytest.fixture
def driver():
    connections = []

    def connect(*args, **kwargs):
        con = RawConnection(*args, **kwargs)
        connections.append(con)
        return con

    return SimpleNamespace(connect=connect, threadsafety=2, connections=connections,
                           OperationalError=OperationalError)
