"""Core behavior tests using a small in-memory DB-API 2 test driver."""

import types

import pytest

from dbutils.persistent_db import PersistentDB
from dbutils.pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    TooManyConnectionsError,
)
from dbutils.simple_pooled_db import PooledDB as SimplePooledDB
from dbutils.steady_db import SteadyDBError, connect


class OperationalError(Exception):
    pass


class FakeCursor:
    def __init__(self, con):
        self.con = con
        self.closed = False
        self.rows = []

    def execute(self, sql, *args):
        if not self.con.valid:
            raise OperationalError("connection lost")
        parts = sql.split()
        word = parts[0].lower()
        self.con.num_uses += 1
        self.con.num_queries += 1
        if word == "set" and len(parts) > 1:
            self.con.session.append(parts[1].lower())
        else:
            self.con.session.append(word)
        if word == "select":
            value = parts[1] if len(parts) > 1 else "1"
            self.rows = [(value,)]
        return None

    def fetchone(self):
        return self.rows.pop(0) if self.rows else None

    def fetchall(self):
        rows, self.rows = self.rows, []
        return rows

    def close(self):
        if not self.closed:
            self.closed = True
            self.con.open_cursors -= 1


class FakeConnection:
    def __init__(self, **kwargs):
        self.valid = True
        self.open_cursors = 0
        self.num_uses = 0
        self.num_queries = 0
        self.session = []
        self.database = kwargs.get("database")

    def cursor(self):
        if not self.valid:
            raise OperationalError("connection lost")
        self.open_cursors += 1
        return FakeCursor(self)

    def _check(self):
        if not self.valid:
            raise OperationalError("connection lost")

    def begin(self):
        self._check()
        self.session.append("begin")

    def commit(self):
        self._check()
        self.session.append("commit")

    def rollback(self):
        self._check()
        self.session.append("rollback")

    def close(self):
        self.valid = False


class FakeDBAPI(types.ModuleType):
    def __init__(self):
        super().__init__("fake_dbapi")
        self.paramstyle = "qmark"
        self.threadsafety = 2
        self.OperationalError = OperationalError

    def connect(self, **kwargs):
        return FakeConnection(**kwargs)


@pytest.fixture
def dbapi():
    return FakeDBAPI()


def test_steady_connection_lifecycle(dbapi):
    db = connect(dbapi, maxusage=5, closeable=True)
    assert db._usage == 0
    assert db._con.open_cursors == 0
    cursor = db.cursor()
    assert db._con.open_cursors == 1
    cursor.execute("select one")
    assert cursor.fetchone() == ("one",)
    assert db._usage == 1
    assert db._con.num_queries == 1
    cursor.close()
    assert db._con.open_cursors == 0
    db.close()
    assert db._con.valid is False
    db.cursor()
    assert db._con.valid is True


def test_steady_setsession_and_context_manager(dbapi):
    db = connect(
        dbapi,
        setsession=["set timezone to UTC"],
        closeable=True,
    )
    assert db._setsession_sql == ("set timezone to UTC",)
    assert "timezone" in db._con.session
    with db:
        db.cursor().execute("select value")
    assert "commit" in db._con.session


def test_persistent_thread_affinity_and_limit(dbapi):
    persist = PersistentDB(
        dbapi,
        maxusage=100,
        setsession=["set timezone to UTC"],
        closeable=False,
    )
    db1 = persist.connection()
    db2 = persist.connection()
    assert db1 is db2
    cursor = db1.cursor()
    cursor.execute("select one")
    cursor.close()
    assert db1._usage == 1
    assert db1._con.num_uses == 1
    db1.close()
    assert db1._con.valid is True


def test_pool_limits_and_reuse(dbapi):
    pool = PooledDB(dbapi, mincached=2, maxcached=2, maxconnections=2)
    assert len(pool._idle_cache) == 2
    held1 = pool.connection(shareable=False)
    held2 = pool.connection(shareable=False)
    with pytest.raises(TooManyConnectionsError):
        pool.connection(shareable=False)
    held1.close()
    held2.close()
    assert len(pool._idle_cache) == 2


def test_pool_shared_connections(dbapi):
    pool = PooledDB(dbapi, maxshared=1, maxconnections=1)
    db1 = pool.connection()
    db2 = pool.connection()
    assert db1._shared is db2._shared
    assert id(db1._shared.con) in pool._shared_cache
    db1.close()
    db2.close()
    assert db1._shared.shared == 0


def test_pool_rejects_non_threadsafe_driver(dbapi):
    dbapi.threadsafety = 0
    with pytest.raises(NotSupportedError):
        PooledDB(dbapi)
    assert issubclass(TooManyConnectionsError, PooledDBError)
    assert issubclass(InvalidConnectionError, PooledDBError)
    assert issubclass(InvalidConnectionError, SteadyDBError)


def test_simple_pool_transparent_close(dbapi):
    pool = SimplePooledDB(dbapi, 2, database="mydb")
    db = pool.connection()
    assert db.database == "mydb"
    assert db.open_cursors == 0
    db.cursor()
    assert db.open_cursors == 1
    db.close()
    assert not hasattr(db, "open_cursors")
    db = pool.connection()
    assert db.open_cursors == 1
    assert db.database == "mydb"


def test_optional_pool_variants(dbapi):
    from dbutils.dynamic_pooled_db import DynamicPooledDB
    from dbutils.health_check_pooled_db import HealthCheckPooledDB
    from dbutils.performance_optimized_pooled_db import (
        PerformanceOptimizedPooledDB,
    )
    from dbutils.resource_allocation_pooled_db import (
        ResourceAllocationPooledDB,
    )

    pool = DynamicPooledDB(dbapi, mincached=2, maxcached=5)
    pool.dynamic_expand()
    assert pool._maxcached > 5
    pool.dynamic_shrink()
    assert pool._maxcached < 5
    pool.auto_cleanup()

    health = HealthCheckPooledDB(dbapi, mincached=2, maxcached=5)
    health.health_check()
    assert all(con.valid for con in health._idle_cache)
    report = health.health_report()
    assert "valid_connections" in report
    assert "invalid_connections" in report

    resource = ResourceAllocationPooledDB(dbapi, allocation_strategy="fair")
    resource.ensure_fairness()
    resource.optimize_efficiency()
    resource.dynamic_adjust_strategy()
    assert resource._fairness_enabled
    assert resource._efficiency_enabled
    assert resource._dynamic_strategy_enabled

    performance = PerformanceOptimizedPooledDB(dbapi)
    db = performance.connection()
    db.close()
    report = performance.performance_report()
    assert "connection_acquisition_time" in report
    assert "connection_release_time" in report
