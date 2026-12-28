"""Tests for the advanced pools (spec nodes 9-12)."""

import pytest
from mock_db import make_pgdb

from dbutils.dynamic_pooled_db import DynamicPooledDB
from dbutils.health_check_pooled_db import HealthCheckPooledDB
from dbutils.performance_optimized_pooled_db import PerformanceOptimizedPooledDB
from dbutils.resource_allocation_pooled_db import ResourceAllocationPooledDB


@pytest.fixture
def pgdb():
    return make_pgdb()


def test_dynamic_pool(pgdb):
    pool = DynamicPooledDB(
        creator=pgdb, mincached=5, maxcached=20, maxconnections=50,
        blocking=True, maxusage=1000,
        setsession=['set datestyle to german'])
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


def test_health_check_pool(pgdb):
    pool = HealthCheckPooledDB(
        creator=pgdb, mincached=5, maxcached=20, maxconnections=50,
        blocking=True, maxusage=1000,
        setsession=['set datestyle to german'],
        health_check_interval=60)
    db = pool.connection()
    pool.health_check()
    assert all(con.valid for con in pool._idle_cache)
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


def test_health_check_revives_dead_connections(pgdb):
    pool = HealthCheckPooledDB(pgdb, 3, health_check_interval=0)
    for con in pool._idle_cache:
        con._con.valid = False
    assert pool.health_check() == 3
    assert all(con.valid for con in pool._idle_cache)
    for con in pool._idle_cache:
        con._con.valid = False
    assert pool.auto_cleanup_invalid() == 3
    assert len(pool._idle_cache) == 3
    assert all(con.valid for con in pool._idle_cache)


def test_resource_allocation_pool(pgdb):
    pool = ResourceAllocationPooledDB(
        creator=pgdb, mincached=5, maxcached=20, maxconnections=50,
        blocking=True, maxusage=1000,
        setsession=['set datestyle to german'],
        allocation_strategy='fair')
    db = pool.connection()
    pool.set_allocation_strategy('efficient')
    assert pool._allocation_strategy == 'efficient'
    pool.set_priority('high')
    assert pool._priority == 'high'
    pool.ensure_fairness()
    assert pool._fairness_enabled is True
    pool.optimize_efficiency()
    assert pool._efficiency_enabled is True
    pool.dynamic_adjust_strategy()
    assert pool._dynamic_strategy_enabled is True
    db.close()
    with pytest.raises(ValueError):
        pool.set_allocation_strategy('unknown')


def test_performance_optimized_pool(pgdb):
    pool = PerformanceOptimizedPooledDB(
        creator=pgdb, mincached=5, maxcached=20, maxconnections=50,
        blocking=True, maxusage=1000,
        setsession=['set datestyle to german'],
        performance_optimization=True)
    db = pool.connection()
    report = pool.performance_report()
    assert isinstance(report, dict)
    assert 'connection_acquisition_time' in report
    assert 'connection_release_time' in report
    pool.optimize_connection_acquisition()
    assert pool._acquisition_optimized is True
    pool.optimize_cache_strategy()
    assert pool._cache_strategy_optimized is True
    pool.optimize_concurrency()
    assert pool._concurrency_optimized is True
    pool.set_performance_tuning_config(acquisition_timeout=10, release_timeout=5)
    assert pool._acquisition_timeout == 10
    assert pool._release_timeout == 5
    db.close()
    report = pool.performance_report()
    assert report['total_acquisitions'] >= 1
    assert report['total_releases'] >= 1
