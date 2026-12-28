"""Behavioral tests using SQLite and a local classic PostgreSQL test double."""
import gc
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace

import pytest

from dbutils import (
    DynamicPooledDB, HealthCheckPooledDB, InvalidConnectionError, NotSupportedError,
    PerformanceOptimizedPooledDB, PersistentDB, PersistentPg, PooledDB, PooledPg,
    ResourceAllocationPooledDB, SimplePooledDB, SimplePooledPg, SteadyPgConnection,
    TooManyConnectionsError, connect,
)


class Driver:
    threadsafety = 2
    OperationalError = sqlite3.OperationalError

    @staticmethod
    def connect():
        return sqlite3.connect(':memory:', check_same_thread=False)


def scalar(db, sql):
    with db.cursor() as cur:
        cur.execute(sql)
        return cur.fetchone()[0]


def test_steady_reconnect_and_sessions():
    db = connect(sqlite3, 2, ['pragma foreign_keys=on'], database=':memory:')
    first = db._con
    with db.cursor() as cur:
        for expected in (1, 2, 1):
            cur.execute('pragma foreign_keys')
            assert cur.fetchone() == (1,)
            assert db._usage == expected
        assert db._con is not first
        db._con.close()
        cur.execute('select 3')
        assert cur.fetchone() == (3,)
    db.close()
    assert scalar(db, 'pragma foreign_keys') == 1


def test_transactions_survive_usage_limit_and_rollback(tmp_path):
    db = connect(sqlite3, 1, database=tmp_path / 'data.sqlite')
    with db:
        db.cursor().execute('create table sample (n int)')
        db.cursor().execute('insert into sample values (1)')
        assert db._usage == 2
    with pytest.raises(RuntimeError), db:
        db.cursor().execute('insert into sample values (2)')
        raise RuntimeError
    assert scalar(db, 'select count(*) from sample') == 1
    db.begin()
    raw = db._con
    raw.close()
    with pytest.raises(sqlite3.ProgrammingError):
        db.cursor()
    assert db._con is raw


def test_persistent_thread_affinity():
    store = PersistentDB(Driver)
    db = store.connection()
    db.close()
    assert store.dedicated_connection() is db
    with ThreadPoolExecutor(1) as executor:
        other = executor.submit(store.connection).result()
        assert executor.submit(store.connection).result() is other
        assert other is not db
    assert store.steady_connection() is not db


def test_sharing_limits_and_rollback():
    pool = PooledDB(Driver, mincached=2, maxcached=2, maxshared=1, maxconnections=2)
    a, b = pool.connection(), pool.connection()
    assert a._con is b._con
    assert pool._shared_cache[0].shared == 2
    with pytest.raises(NotSupportedError):
        a.begin()
    b.close()
    a.begin()
    with pool.dedicated_connection() as exclusive:
        assert exclusive._con is not a._con
        with pytest.raises(TooManyConnectionsError):
            pool.connection()
    a.rollback()
    a.close()
    a.close()
    with pytest.raises(InvalidConnectionError):
        a.cursor()
    assert pool._connections == 0 and len(pool._idle_cache) == 2
    pool.close()


def test_pool_limits_and_thread_waiting():
    with pytest.raises(NotSupportedError, match='not thread-safe'):
        PooledDB(SimpleNamespace(connect=Driver.connect, threadsafety=0))
    pool = PooledDB(Driver, maxconnections=1, blocking=True)
    first = pool.connection()
    first.cursor().execute('create table sample (n int)')
    first.cursor().execute('insert into sample values (2)')
    waiting = Event()

    def read():
        waiting.set()
        with pool.connection() as second:
            return scalar(second, 'select count(*) from sample')

    with ThreadPoolExecutor(1) as executor:
        result = executor.submit(read)
        assert waiting.wait(1)
        assert not result.done()
        first.close()
        assert result.result(timeout=2) == 0
    pool.close()
    with pytest.raises(InvalidConnectionError):
        pool.connection()


def test_simple_pool_returns_driver_state():
    pool = SimplePooledDB(Driver, 1)
    db = pool.connection()
    cur = db.cursor()
    cur.execute('select 42')
    raw = db._con
    db.close()
    assert not hasattr(db, 'cursor')
    with pool.getConnection() as again:
        assert again._con is raw
        assert cur.fetchone() == (42,)
        cur.close()
    del again
    lease = pool.connection()
    del lease
    gc.collect()
    assert len(pool._idle) == 1
    pool.close()


def test_dynamic_pool():
    pool = DynamicPooledDB(Driver, mincached=5, maxcached=20, maxconnections=50)
    assert pool.dynamic_expand() > 20
    assert pool.dynamic_shrink() < 20
    pool.dynamic_adjust_config(mincached=10, maxcached=30)
    assert len(pool._idle_cache) == 10
    with pool.connection() as db:
        pool.auto_cleanup()
        assert scalar(db, 'select 1') == 1
    pool.close()


def test_idle_health_and_cleanup():
    with HealthCheckPooledDB(Driver, mincached=2, health_check_interval=0) as pool:
        pool._idle_cache[0]._con.close()
        assert pool.health_report()['invalid_connections'] == 1
        pool.health_check()
        assert pool.health_report()['valid_connections'] == 2
        pool._idle_cache[1]._con.close()
        pool.auto_cleanup_invalid()
        assert len(pool._idle_cache) == 1


def test_performance_deadline_and_counters():
    with PerformanceOptimizedPooledDB(Driver, maxconnections=1, blocking=True) as pool:
        pool.set_performance_tuning_config(0.01, 1)
        with pool.connection():
            with pytest.raises(TooManyConnectionsError, match='timed out'):
                pool.connection()
        report = pool.performance_report()
        assert report['acquisitions'] == report['physical_returns'] == 1
        assert report['connection_acquisition_time'] > 0
        assert report['connection_release_time'] > 0


def test_allocation_strategy():
    with ResourceAllocationPooledDB(Driver, mincached=2) as pool:
        first, last = pool._idle_cache
        pool.optimize_efficiency()
        with pool.connection() as db:
            assert db._con is last
        pool.ensure_fairness()
        with pool.connection() as db:
            assert db._con is first
        pool.set_priority('high')
        pool.dynamic_adjust_strategy()
        assert pool._dynamic_strategy_enabled


class Classic:
    def __init__(self, dbname='test'):
        self.db = SimpleNamespace(status=True, valid=True)
        self.dbname = dbname
        self.session = []
        self.num_queries = 0

    def query(self, sql):
        if not self.db.valid:
            raise ConnectionError('lost')
        cmd, _, arg = sql.partition(' ')
        if cmd == 'select':
            self.num_queries += 1
            return arg
        self.session.append(arg.split()[0] if cmd == 'set' else cmd)

    def get_tables(self):
        return ['sample']

    def reset(self):
        self.__init__(self.dbname)

    def close(self):
        self.db.status = self.db.valid = False


@pytest.fixture
def pg(monkeypatch):
    module = SimpleNamespace(DB=Classic, OperationalError=ConnectionError)
    monkeypatch.setitem(sys.modules, 'pg', module)
    return module


def test_classic_postgres(pg):
    db = SteadyPgConnection(2, ['set timezone to UTC'], dbname='mydb')
    for usage in (1, 2, 1):
        assert db.query('select value') == 'value'
        assert db.num_queries == db._usage == usage
    db.begin()
    db.query('select another')
    db.query('select last')
    db.end()
    assert db.session == ['timezone', 'begin', 'end']
    db.reset()
    assert db.session == ['timezone'] and db._usage == 0
    db.close()
    assert not db.db.valid
    assert db.get_tables() == ['sample']
    db.db.valid = False
    assert db.query('select recovered') == 'recovered'
    db.reopen()
    assert db._usage == db.num_queries == 0


def test_postgres_managers(pg):
    store = PersistentPg(dbname='mydb')
    db = store.connection()
    db.close()
    assert db is store.connection() and db.db.valid
    with PooledPg(mincached=1) as pool:
        with pool.connection() as db:
            assert db.query('select pooled') == 'pooled'
    simple = SimplePooledPg(1)
    with simple.getConnection() as db:
        assert db.query('select simple') == 'simple'
    simple.close()
    with PooledPg(creator=Driver) as pool:
        with pool.connection() as db:
            assert scalar(db, 'select 8') == 8
