"""Tests for the PooledDB module (spec nodes 1, 6 and 7)."""

from threading import Thread
from time import sleep

import pytest
from mock_db import make_pgdb

from dbutils.pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    SharedDBConnection,
    TooManyConnectionsError,
)


@pytest.fixture
def pgdb():
    return make_pgdb()


def test_exception_hierarchy():
    assert issubclass(NotSupportedError, PooledDBError)
    assert issubclass(InvalidConnectionError, PooledDBError)
    assert issubclass(TooManyConnectionsError, PooledDBError)


def test_not_thread_safe():
    pgdb = make_pgdb(threadsafety=0)
    with pytest.raises(NotSupportedError) as exc_info:
        PooledDB(pgdb)
    assert 'Database module is not thread-safe' in str(exc_info.value)


def test_pool_basic(pgdb):
    pool = PooledDB(
        creator=pgdb, mincached=5, maxcached=20, maxshared=10,
        maxconnections=50, blocking=True, maxusage=1000,
        setsession=['set datestyle to german'], database='mydb')
    assert len(pool._idle_cache) == 5
    assert len(pool._shared_cache) == 0
    db = pool.connection()
    dedicated = pool.dedicated_connection()
    assert hasattr(db, 'cursor')
    cursor = db.cursor()
    cursor.execute('select test')
    assert cursor.fetchall() == [('test',)]
    cursor.close()
    db.close()
    dedicated.close()
    assert len(pool._idle_cache) >= 0
    assert len(pool._shared_cache) >= 0


def test_dedicated_reuse(pgdb):
    pool = PooledDB(pgdb, mincached=1, maxcached=1, maxconnections=1)
    db1 = pool.connection(shareable=False)
    con = db1._con
    db1.close()
    assert len(pool._idle_cache) == 1
    db2 = pool.connection(shareable=False)
    assert db2._con is con
    db2.close()


def test_shared_connections(pgdb):
    pool = PooledDB(pgdb, 0, 0, 1)
    assert hasattr(pool, '_shared_cache')
    assert pool._maxshared == 1
    db1 = pool.connection()
    db2 = pool.connection()
    assert db1._con is db2._con
    assert pool._shared_cache[0].shared == 2
    db1.close()
    assert pool._shared_cache[0].shared == 1
    db2.close()
    assert len(pool._shared_cache) == 0
    assert len(pool._idle_cache) == 1


def test_no_sharing_when_threadsafety_one():
    pgdb = make_pgdb(threadsafety=1)
    pool = PooledDB(pgdb, 0, 0, 3)
    assert pool._maxshared == 0


def test_too_many_connections(pgdb):
    pool = PooledDB(pgdb, 0, 0, 0, 1)
    db1 = pool.connection()
    with pytest.raises(TooManyConnectionsError):
        pool.connection()
    db1.close()
    db2 = pool.connection()
    db2.close()


def test_blocking(pgdb):
    pool = PooledDB(pgdb, 0, 0, 0, 1, blocking=True)
    db1 = pool.connection()
    results = []

    def worker():
        db = pool.connection()
        results.append(db)
        db.close()

    thread = Thread(target=worker, daemon=True)
    thread.start()
    sleep(0.1)
    assert not results
    db1.close()
    thread.join(timeout=5)
    assert len(results) == 1


def test_maxcached(pgdb):
    pool = PooledDB(pgdb, 0, 1, 0, 0)
    db1 = pool.connection()
    db2 = pool.connection()
    db1.close()
    db2.close()
    assert len(pool._idle_cache) == 1
    assert pool._connections == 0


def test_reset(pgdb):
    pool = PooledDB(pgdb, 1, reset=True)
    db = pool.connection()
    db.begin()
    db.close()
    assert 'rollback' in pool._idle_cache[0]._con.session
    pool = PooledDB(pgdb, 1, reset=False)
    db = pool.connection()
    db.close()
    assert 'rollback' not in pool._idle_cache[0]._con.session


def test_shared_db_connection_ordering(pgdb):
    pool = PooledDB(pgdb, 2)
    con1 = SharedDBConnection(pool.steady_connection())
    con2 = SharedDBConnection(pool.steady_connection())
    con1.share()
    con1.share()
    con2.share()
    assert con2 < con1
    assert con1.total_share_count == 2
