"""Focused tests for slice 2: Pg layer and extension pools (C8-C12)."""

import sys
import threading

import pytest

from dbutils.steady_pg import SteadyPgConnection
from dbutils.persistent_pg import PersistentPg
from dbutils.pooled_pg import (
    InvalidConnectionError, PooledPg, PooledPgError, TooManyConnectionsError)
from dbutils import simple_pooled_pg
from dbutils.dynamic_pooled_db import DynamicPooledDB
from dbutils.health_check_pooled_db import HealthCheckPooledDB
from dbutils.resource_allocation_pooled_db import ResourceAllocationPooledDB
from dbutils.performance_optimized_pooled_db import PerformanceOptimizedPooledDB

from . import mock_dbapi as pgdb
from . import mock_pg


@pytest.fixture(autouse=True)
def pg_module(monkeypatch):
    """Provide the mock pg module as if PyGreSQL were installed."""
    monkeypatch.setitem(sys.modules, 'pg', mock_pg)


def test_steady_pg_node5():
    db = SteadyPgConnection(
        maxusage=10, setsession=['set timezone to UTC'], closeable=True,
        dbname='testdb', user='testuser')
    assert db.db.status is True
    assert db.db.valid is True
    assert db.num_queries == 0
    assert tuple(db.session) == ('timezone',)
    for i in range(3):
        assert db.query(f'select test{i}') == f'test{i}'
        assert db.num_queries == i + 1
    assert db._usage == 3
    db.begin()
    assert 'begin' in db.session
    db.query('select test')
    db.commit()
    assert 'commit' in db.session
    db.reopen()
    assert db._usage == 0
    assert db.num_queries == 0
    db.close()
    try:
        status = db.db.status
    except AttributeError:
        status = False
    assert not status
    assert db.query('select test1') == 'test1'
    assert db._usage == 1
    assert db.get_tables() == ['users', 'orders']
    db.reset()
    db.end()


def test_steady_pg_positional_and_maxusage():
    # spec-style positional call (maxusage, setsession, closeable)
    db = SteadyPgConnection(3, ['set datestyle to german'], True)
    assert 'datestyle' in db.session
    for i in range(7):
        db.query(f'select {i}')
        assert db._usage == i % 3 + 1
    db.close()
    assert db.db is None


def test_steady_pg_failover():
    db = SteadyPgConnection()
    db.db.status = False  # simulate connection loss
    assert db.query('select test') == 'test'
    assert db.db.status is True


def test_persistent_pg():
    persist = PersistentPg(
        maxusage=1000, setsession=['set timezone to UTC'], closeable=False)
    db1 = persist.connection()
    db2 = persist.connection()
    assert db1 is db2
    assert db1.query('select test') == 'test'
    db1.close()
    assert db1.db.status is True  # close ignored
    results = {}

    def worker():
        results['db'] = persist.connection()

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert results['db'] is not db1
    assert persist.steady_connection() is not db1


def test_pooled_pg():
    assert issubclass(InvalidConnectionError, PooledPgError)
    assert issubclass(TooManyConnectionsError, PooledPgError)
    pool = PooledPg(2, 5, 1, 10, setsession=['set timezone to UTC'])
    assert len(pool._idle_cache) == 2
    db1 = pool.connection()
    db2 = pool.connection()
    assert db1._con is db2._con  # shared
    assert db1.query('select test') == 'test'
    db1.close()
    db2.close()
    assert len(pool._shared_cache) == 0
    dedicated = pool.dedicated_connection()
    dedicated.close()

    pool = PooledPg(0, 0, 0, 1)
    db = pool.connection()
    with pytest.raises(TooManyConnectionsError):
        pool.connection()
    db.close()


def test_simple_pooled_pg():
    pool = simple_pooled_pg.PooledPg(3, dbname='mydb', user='user')
    db = pool.connection()
    assert db.dbname == 'mydb'
    assert db.query('select test') == 'test'
    db.close()
    assert not hasattr(db, 'num_queries')
    db2 = pool.getConnection()
    assert db2.user == 'user'
    db2.close()


def test_dynamic_pooled_db_node9():
    pool = DynamicPooledDB(
        pgdb, mincached=5, maxcached=20, maxconnections=50, blocking=True,
        maxusage=1000, setsession=['set datestyle to german'])
    db = pool.connection()
    pool.dynamic_expand()
    assert pool._maxcached > 20
    pool.dynamic_shrink()
    assert pool._maxcached < 20
    pool.auto_cleanup()
    assert len(pool._idle_cache) < pool._maxcached
    pool.dynamic_adjust_config(mincached=10, maxcached=30)
    assert pool._mincached == 10
    assert pool._maxcached == 30
    assert len(pool._idle_cache) >= 10
    db.close()


def test_health_check_pooled_db_node10():
    pool = HealthCheckPooledDB(
        pgdb, mincached=5, maxcached=20, maxconnections=50, blocking=True,
        maxusage=1000, setsession=['set datestyle to german'],
        health_check_interval=60)
    db = pool.connection()
    pool.health_check()
    assert all(con.valid for con in pool._idle_cache)
    pool._idle_cache[0]._con.valid = False  # simulate a broken idle con
    pool.auto_cleanup_invalid()
    assert all(con.valid for con in pool._idle_cache)
    report = pool.health_report()
    assert isinstance(report, dict)
    assert 'valid_connections' in report
    assert 'invalid_connections' in report
    db._con.valid = False
    cursor = db.cursor()  # automatic reconnection
    assert db._con.valid is True
    cursor.close()
    db.close()


def test_resource_allocation_pooled_db_node11():
    pool = ResourceAllocationPooledDB(
        pgdb, mincached=5, maxcached=20, maxconnections=50, blocking=True,
        maxusage=1000, setsession=['set datestyle to german'],
        allocation_strategy='fair')
    db = pool.connection()
    pool.set_allocation_strategy('efficient')
    assert pool._allocation_strategy == 'efficient'
    with pytest.raises(ValueError):
        pool.set_allocation_strategy('bogus')
    pool.set_priority('high')
    assert pool._priority == 'high'
    pool.ensure_fairness()
    assert pool._fairness_enabled is True
    pool.optimize_efficiency()
    assert pool._efficiency_enabled is True
    pool.dynamic_adjust_strategy()
    assert pool._dynamic_strategy_enabled is True
    db.close()


def test_performance_optimized_pooled_db_node12():
    pool = PerformanceOptimizedPooledDB(
        pgdb, mincached=5, maxcached=20, maxconnections=50, blocking=True,
        maxusage=1000, setsession=['set datestyle to german'],
        performance_optimization=True)
    db = pool.connection()
    db.close()
    report = pool.performance_report()
    assert isinstance(report, dict)
    assert 'connection_acquisition_time' in report
    assert 'connection_release_time' in report
    assert report['acquisition_stats']['count'] >= 1
    assert report['release_stats']['count'] >= 1
    pool.optimize_connection_acquisition()
    assert pool._acquisition_optimized is True
    pool.optimize_cache_strategy()
    assert pool._cache_strategy_optimized is True
    pool.optimize_concurrency()
    assert pool._concurrency_optimized is True
    pool.set_performance_tuning_config(acquisition_timeout=10, release_timeout=5)
    assert pool._acquisition_timeout == 10
    assert pool._release_timeout == 5


def test_lazy_package_exports():
    import dbutils
    assert dbutils.SteadyPgConnection is SteadyPgConnection
    assert dbutils.PersistentPg is PersistentPg
    assert dbutils.PooledPg is PooledPg
    assert dbutils.DynamicPooledDB is DynamicPooledDB
    assert dbutils.HealthCheckPooledDB is HealthCheckPooledDB
    assert dbutils.ResourceAllocationPooledDB is ResourceAllocationPooledDB
    assert dbutils.PerformanceOptimizedPooledDB is PerformanceOptimizedPooledDB
    assert dbutils.simple_pooled_pg is simple_pooled_pg
