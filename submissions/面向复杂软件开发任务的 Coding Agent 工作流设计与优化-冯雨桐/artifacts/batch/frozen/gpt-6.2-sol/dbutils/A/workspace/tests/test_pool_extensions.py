"""Verify the specialized pools change allocation or lifecycle behavior."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import monotonic, sleep

import pytest

from dbutils import (
    DynamicPooledDB, HealthCheckPooledDB, PerformanceOptimizedPooledDB,
    ResourceAllocationPooledDB, TooManyConnectionsError,
)


def test_dynamic_cache_grows_under_load_and_reconfigures(driver):
    pool = DynamicPooledDB(driver, mincached=1, maxcached=2, maxconnections=5)
    leases = [pool.connection() for _ in range(3)]
    assert pool._maxcached == 3
    for con in leases:
        con.close()
    assert pool.auto_cleanup() == 2
    pool.dynamic_expand()
    assert pool.dynamic_shrink() == 2
    pool.dynamic_adjust_config(mincached=3, maxcached=4)
    assert len(pool._idle_cache) == 3
    assert pool._maxcached == 4
    pool.close()


def test_dynamic_pool_reclaims_cache_after_idle_interval(driver, monkeypatch):
    clock = [0]
    monkeypatch.setattr('dbutils.dynamic_pooled_db.monotonic', lambda: clock[0])
    pool = DynamicPooledDB(driver, mincached=1, maxcached=4, idle_timeout=10)
    leases = [pool.connection() for _ in range(3)]
    for con in leases:
        con.close()
    assert len(pool._idle_cache) == 3
    clock[0] = 15
    with pool.connection():
        assert pool._maxcached == 2 and not pool._idle_cache
    assert len(pool._idle_cache) == 1
    pool.close()


def test_health_report_cleanup_and_recovery(driver):
    pool = HealthCheckPooledDB(driver, mincached=2, health_check_interval=0)
    pool._idle_cache[0]._con.valid = False
    assert pool.health_report() == {'valid_connections': 1, 'invalid_connections': 1}
    assert pool.auto_cleanup_invalid() == 1
    assert pool.health_check() == {'valid_connections': 1, 'invalid_connections': 0}
    with pool.dedicated_connection() as con:
        con._con._con.valid = False
        assert con.cursor().execute('select').fetchone() == ('select',)
    pool.close()


def test_waiting_requests_use_priority_and_fifo_order(driver):
    pool = ResourceAllocationPooledDB(driver, maxconnections=1, blocking=True)
    held = pool.connection()
    order = []

    def wait(priority, number):
        with pool.connection(priority=priority, timeout=2):
            order.append(number)

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = []
        for number, priority in enumerate(('low', 'high', 'high')):
            futures.append(executor.submit(wait, priority, number))
            deadline = monotonic() + 1
            while len(pool._waiters) <= number:
                assert monotonic() < deadline
                sleep(0.001)
        held.close()
        for future in futures:
            future.result(2)
    assert order == [1, 2, 0]
    pool.close()


def test_optimized_pool_opens_dedicated_connections_in_parallel(driver):
    connect = driver.connect
    synchronize = Barrier(2, timeout=2)

    def slow_connect():
        synchronize.wait()
        return connect()

    driver.connect = slow_connect
    pool = PerformanceOptimizedPooledDB(driver, performance_optimization=True,
                                        blocking=True, maxconnections=2)
    with ThreadPoolExecutor(max_workers=2) as executor:
        a, b = (executor.submit(pool.dedicated_connection) for _ in range(2))
        first, second = a.result(3), b.result(3)
    pool.set_performance_tuning_config(acquisition_timeout=0, release_timeout=1)
    with pytest.raises(TooManyConnectionsError):
        pool.connection()
    first.close()
    second.close()
    report = pool.performance_report()
    assert report['connection_acquisition_count'] == 3
    assert report['connection_release_count'] == 2
    assert report['connection_acquisition_time'] > 0
    pool.close()
