"""Exercise pool limits, shared leases and state reset."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from dbutils import (
    InvalidConnectionError, NotSupportedError, PooledDB,
    SimplePooledDB, TooManyConnectionsError,
)


def test_dedicated_limit_cache_reset_and_idempotent_close(driver):
    pool = PooledDB(driver, mincached=1, maxcached=1, maxconnections=2)
    a, b = pool.dedicated_connection(), pool.dedicated_connection()
    raw_a, raw_b = a._con._con, b._con._con
    with pytest.raises(TooManyConnectionsError):
        pool.connection()
    a.close()
    a.close()
    b.close()
    assert raw_a.valid and not raw_b.valid
    with pytest.raises(InvalidConnectionError):
        a.cursor()
    with pool.connection() as con:
        assert con._con._con is raw_a
        assert con.session == ['rollback']
    pool.close()
    assert not raw_a.valid


def test_blocking_wait_and_timeout(driver):
    pool = PooledDB(driver, maxconnections=1, blocking=True)
    held = pool.connection()
    with pytest.raises(TooManyConnectionsError):
        pool.connection(timeout=0)
    entered = Event()

    def waiter():
        entered.set()
        with pool.connection(timeout=2) as con:
            return con.valid

    with ThreadPoolExecutor(max_workers=1) as threads:
        future = threads.submit(waiter)
        assert entered.wait(1)
        assert not future.done()
        held.close()
        assert future.result(2)
    pool.close()


def test_shared_connections_reference_count_and_skip_transactions(driver):
    pool = PooledDB(driver, maxconnections=2, maxshared=1)
    first = pool.connection()
    second = pool.connection()
    assert first._con is second._con
    assert pool._shared_cache[0].shared == 2
    second.close()
    first.begin()
    with pool.connection() as other:
        assert other._con is not first._con
    first.commit()
    first.close()
    assert not pool._shared_cache
    assert pool._connections == 0
    pool.close()


def test_thread_safety_rules(driver):
    driver.threadsafety = 1
    assert PooledDB(driver, maxshared=2)._maxshared == 0
    driver.threadsafety = 0
    with pytest.raises(NotSupportedError, match='not thread-safe'):
        PooledDB(driver)


def test_pool_close_retires_outstanding_lease(driver):
    pool = PooledDB(driver, maxconnections=1)
    con = pool.connection()
    raw = con._con._con
    pool.close()
    assert con.valid
    con.close()
    assert not raw.valid
    with pool.connection() as new:
        assert new.valid
    pool.close()


def test_simple_pool_preserves_driver_state_and_opens_overflow(driver):
    pool = SimplePooledDB(driver, 1, database='example')
    first = pool.connection()
    assert first.database == 'example'
    cursor = first.cursor()
    first.close()
    assert not hasattr(first, 'open_cursors')
    with pool.getConnection() as reused:
        assert reused.open_cursors == 1
        with pool.connection() as extra:
            assert extra.open_cursors == 0
        cursor.close()
    assert len(pool._cache) == 1
    assert len(driver.connections) == 2
    pool.close()
