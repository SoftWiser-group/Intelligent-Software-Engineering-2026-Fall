"""Tests for the classic PyGreSQL wrappers using a local fake driver."""

import types

import pytest

import dbutils.steady_pg as steady_pg
from dbutils.persistent_pg import PersistentPg
from dbutils.pooled_pg import PooledPg
from dbutils.simple_pooled_pg import PooledPg as SimplePooledPg
from dbutils.steady_pg import SteadyPgConnection


class PgError(Exception):
    pass


class FakePgConnection:
    def __init__(self, **kwargs):
        self.valid = True
        self.status = True
        self.session = []
        self.num_queries = 0
        self.num_uses = 0
        self.database = kwargs.get("dbname")

    def query(self, sql, *args):
        if not self.valid:
            raise PgError("connection lost")
        parts = sql.split()
        word = parts[0].lower()
        self.num_queries += 1
        self.num_uses += 1
        if word == "set" and len(parts) > 1:
            self.session.append(parts[1].lower())
        else:
            self.session.append(word)
        if word == "select":
            return parts[1] if len(parts) > 1 else "1"
        return None

    def begin(self):
        self.session.append("begin")

    def commit(self):
        self.session.append("commit")

    def end(self):
        self.session.append("end")

    def rollback(self):
        self.session.append("rollback")

    def get_tables(self):
        return ["users"]

    def close(self):
        self.valid = False
        self.status = False


class FakePgModule(types.ModuleType):
    def __init__(self):
        super().__init__("pg")
        self.threadsafety = 1
        self.PgError = PgError

    def connect(self, **kwargs):
        return FakePgConnection(**kwargs)


@pytest.fixture
def fake_pg(monkeypatch):
    module = FakePgModule()
    monkeypatch.setattr(steady_pg, "pg", module)
    monkeypatch.setattr(steady_pg, "PgConnection", None)
    return module


def test_steady_pg_lifecycle(fake_pg):
    db = SteadyPgConnection(
        maxusage=10,
        setsession=["set timezone to UTC"],
        closeable=True,
        dbname="mydb",
    )
    assert db.db.status is True
    assert db.num_queries == 0
    assert tuple(db.session) == ("timezone",)
    for i in range(3):
        assert db.query("select test%d" % i) == "test%d" % i
    assert db._usage == 3
    db.begin()
    assert "begin" in db.session
    db.commit()
    assert "commit" in db.session
    db.reopen()
    assert db._usage == 0
    assert db.num_queries == 0
    db.close()
    assert not db.db.status
    assert db.query("select again") == "again"
    assert db._usage == 1
    assert db.get_tables() == ["users"]


def test_persistent_and_pooled_pg(fake_pg):
    persist = PersistentPg(maxusage=100, closeable=False, dbname="mydb")
    first = persist.connection()
    second = persist.connection()
    assert first is second
    assert first.query("select one") == "one"

    pool = PooledPg(mincached=1, maxcached=3, maxconnections=3, dbname="mydb")
    db = pool.connection()
    assert db.query("select two") == "two"
    db.close()
    assert len(pool._idle_cache) >= 1


def test_simple_pooled_pg(fake_pg):
    pool = SimplePooledPg(2, dbname="mydb")
    db = pool.connection()
    assert db.database == "mydb"
    db.close()
    db = pool.connection()
    assert db.database == "mydb"
