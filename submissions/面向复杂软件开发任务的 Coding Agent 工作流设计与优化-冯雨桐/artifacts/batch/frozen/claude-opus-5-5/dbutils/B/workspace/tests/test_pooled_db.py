"""Tests for the PooledDB module."""

from threading import Thread

import pytest

from dbutils.pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PersistentDB,  # noqa: F401 (re-export check)
    PooledDB,
    PooledDBError,
    SharedDBConnection,
    TooManyConnectionsError,
    local,  # noqa: F401 (re-export check)
)

from .mock_db import dbapi  # noqa: F401


def test_error_hierarchy():
    for cls in (NotSupportedError, InvalidConnectionError,
                TooManyConnectionsError):
        assert issubclass(cls, PooledDBError)


@pytest.mark.parametrize('threadsafety', [None, 0])
def test_not_threadsafe(dbapi, threadsafety):  # noqa: F811
    dbapi.threadsafety = threadsafety
    with pytest.raises(NotSupportedError,
                       match='Database module is not thread-safe.'):
        PooledDB(dbapi)


def test_mincached_and_maxcached(dbapi):  # noqa: F811
    pool = PooledDB(dbapi, 5, 3)
    assert pool._maxcached == 5  # raised to mincached
    assert len(pool._idle_cache) == 5
    dbs = [pool.connection(False) for _ in range(8)]
    assert len(pool._idle_cache) == 0
    pool._maxcached = 3
    for db in dbs:
        db.close()
    assert len(pool._idle_cache) == 3
    assert pool._connections == 0


def test_dedicated_connection_returns_to_pool(dbapi):  # noqa: F811
    pool = PooledDB(dbapi, 1, database='mydb')
    db = pool.dedicated_connection()
    assert len(pool._idle_cache) == 0
    assert db._con._con.database == 'mydb'
    cursor = db.cursor()
    cursor.execute('select test')
    assert cursor.fetchone() == 'test'
    cursor.close()
    db.close()
    assert len(pool._idle_cache) == 1
    # reset=True issues a rollback on every return to the pool
    # (once after the mincached prefill, once now)
    assert pool._idle_cache[0]._con.session == ['rollback', 'rollback']
    with pytest.raises(InvalidConnectionError):
        db.cursor()


def test_shared_connections(dbapi):  # noqa: F811
    pool = PooledDB(dbapi, 0, 0, 2)
    assert pool._maxshared == 2
    dbs = [pool.connection() for _ in range(5)]
    assert len(pool._shared_cache) == 2
    shares = sorted(c.shared for c in pool._shared_cache)
    assert shares == [2, 3]
    assert all(isinstance(c, SharedDBConnection) for c in pool._shared_cache)
    for db in dbs:
        db.close()
    assert len(pool._shared_cache) == 0
    assert len(pool._idle_cache) == 2


def test_no_sharing_with_threadsafety_one(dbapi):  # noqa: F811
    dbapi.threadsafety = 1
    pool = PooledDB(dbapi, 0, 0, 2)
    assert pool._maxshared == 0
    assert not hasattr(pool, '_shared_cache')
    db1, db2 = pool.connection(), pool.connection()
    assert db1._con is not db2._con


def test_shared_connection_in_transaction_not_shared(dbapi):  # noqa: F811
    pool = PooledDB(dbapi, 0, 0, 1)
    db1 = pool.connection()
    db1.begin()
    pool._blocking = False
    with pytest.raises(TooManyConnectionsError):
        pool.connection()


def test_maxconnections(dbapi):  # noqa: F811
    pool = PooledDB(dbapi, 0, 0, 0, 1)
    db1 = pool.connection()
    with pytest.raises(TooManyConnectionsError):
        pool.connection()
    db1.close()
    db2 = pool.connection()
    db2.close()


def test_blocking(dbapi):  # noqa: F811
    pool = PooledDB(dbapi, 0, 0, 0, 1, blocking=True)
    db1 = pool.connection()
    got = []

    def worker():
        db = pool.connection()
        got.append(db)
        db.close()

    thread = Thread(target=worker)
    thread.start()
    thread.join(0.2)
    assert thread.is_alive() and not got
    db1.close()
    thread.join(2)
    assert not thread.is_alive() and len(got) == 1


def test_maxusage_and_setsession(dbapi):  # noqa: F811
    pool = PooledDB(dbapi, 0, 0, 0, 0, False, 3, ['set datestyle'])
    db = pool.connection()
    for i in range(5):
        cursor = db.cursor()
        cursor.execute(f'select {i}')
        cursor.close()
        assert db._usage == i % 3 + 1
        assert db._con._con.session == ['datestyle']


def test_ping_on_fetch(dbapi):  # noqa: F811
    dbapi.Connection.has_ping = True
    pool = PooledDB(dbapi, 1)
    pool._idle_cache[0]._con.valid = False
    db = pool.connection()
    assert db._con._con.valid is True


def test_context_manager_and_close(dbapi):  # noqa: F811
    pool = PooledDB(dbapi, 0, 0, 1)
    with pool.connection() as db:
        assert len(pool._shared_cache) == 1
        assert db.threadsafety() == 2
    assert len(pool._shared_cache) == 0
    pool.connection(False)
    pool.close()
    assert pool._idle_cache == []
