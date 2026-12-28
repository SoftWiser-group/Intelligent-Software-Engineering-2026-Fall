"""Focused tests for slice 1: core DB-API 2 stack (contracts C1-C7)."""

import threading

import pytest

from dbutils import (
    InvalidConnectionError, NotSupportedError, PersistentDB, PooledDB,
    SharedDBConnection, TooManyConnectionsError, __version__, local)
from dbutils.pooled_db import PooledDBError
from dbutils.persistent_db import PersistentDBError
from dbutils.steady_db import (
    SteadyDBConnection, SteadyDBCursor, SteadyDBError,
    connect as steady_connect)
from dbutils import simple_pooled_db

from . import mock_dbapi as pgdb


def test_package_exports():
    assert __version__
    assert issubclass(NotSupportedError, PooledDBError)
    assert issubclass(InvalidConnectionError, PooledDBError)
    assert issubclass(TooManyConnectionsError, PooledDBError)
    assert local is threading.local


def test_steady_counters_and_reconnect():
    db = steady_connect(
        pgdb, 10000, ['set datestyle to german'], closeable=True)
    assert isinstance(db, SteadyDBConnection)
    assert db._con.valid is True
    assert db._con.open_cursors == 0
    assert db._con.num_uses == 0
    assert db._con.num_queries == 0
    assert 'datestyle' in db._con.session

    cursor = db.cursor()
    assert isinstance(cursor, SteadyDBCursor)
    assert db._con.open_cursors == 1
    cursor.execute('select * from users')
    cursor.fetchone()
    cursor.close()
    assert db._con.open_cursors == 0
    assert db._usage == 1
    assert db._con.num_uses == 1
    assert db._con.num_queries == 1

    db.begin()
    assert 'begin' in db._con.session
    cursor = db.cursor()
    cursor.execute('insert into users values (?, ?)', ('John', 'Doe'))
    db.commit()
    assert 'commit' in db._con.session

    with db as con:
        con.cursor().execute('select * from users')
    assert db._con.session[-1] == 'commit'

    db.close()
    assert db._con.valid is False
    cursor = db.cursor()  # automatically reconnects
    assert db._con.valid is True
    assert 'datestyle' in db._con.session  # session replayed
    cursor.close()


def test_steady_maxusage_wrap():
    db = steady_connect(pgdb, maxusage=5)
    for i in range(10):
        cursor = db.cursor()
        cursor.execute(f'select {i}')
        cursor.close()
        assert db._usage == i % 5 + 1


def test_steady_closeable_false_and_failover():
    db = steady_connect(pgdb, closeable=False)
    db.close()
    assert db._con.valid is True

    db = steady_connect(pgdb, failures=(pgdb.OperationalError,))
    db._con.valid = False  # simulate connection loss
    cursor = db.cursor()
    assert db._con.valid is True
    cursor.execute('select test')
    assert cursor.fetchone() == ('test',)
    cursor.close()


def test_persistent_thread_affinity():
    persist = PersistentDB(
        pgdb, 1000, setsession=['set timezone to UTC'], ping=2,
        closeable=False)
    db1 = persist.connection()
    db2 = persist.connection()
    assert db1 == db2
    cursor = db1.cursor()
    cursor.execute('select * from users')
    cursor.fetchone()
    cursor.close()
    assert db1._usage == 1
    assert db1._con.num_uses == 1
    assert db1._con.num_queries == 1
    assert db1._setsession_sql == ('set timezone to UTC',)
    assert 'timezone' in db1._con.session
    db1.close()
    assert db1._con.valid is True

    results = {}

    def worker():
        results['db'] = persist.connection()

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert results['db'] is not db1
    assert isinstance(persist.thread, threading.local)

    steady = persist.steady_connection()
    assert steady is not db1
    assert persist.dedicated_connection() is db1


def test_persistent_invalid_connection_recovery():
    persist = PersistentDB(pgdb, failures=(pgdb.OperationalError,))
    db = persist.connection()
    db._con.valid = False
    cursor = db.cursor()
    assert db._con.valid is True
    cursor.close()


def test_pooled_exceptions_and_limits():
    class Unsafe:
        threadsafety = 0
        connect = staticmethod(pgdb.connect)

    with pytest.raises(NotSupportedError,
                       match='Database module is not thread-safe'):
        PooledDB(Unsafe)

    pool = PooledDB(pgdb, 0, 0, 0, 1)
    db1 = pool.connection()
    with pytest.raises(TooManyConnectionsError):
        pool.connection()
    db1.close()
    db2 = pool.connection()  # available again
    db2.close()


def test_pooled_caches_and_sharing():
    pool = PooledDB(pgdb, 2, 5, 1, 10, setsession=['set datestyle to german'])
    assert len(pool._idle_cache) == 2
    assert pool._maxshared == 1
    assert hasattr(pool, '_shared_cache')

    db1 = pool.connection()
    db2 = pool.connection()
    assert isinstance(db1._con, SteadyDBConnection)
    assert db1._con is db2._con  # shared
    assert len(pool._shared_cache) == 1
    assert isinstance(pool._shared_cache[0], SharedDBConnection)
    assert pool._shared_cache[0].shared == 2
    db1.close()
    assert len(pool._shared_cache) == 1
    db2.close()
    assert len(pool._shared_cache) == 0
    assert len(pool._idle_cache) >= 1
    # reset on return issued a rollback on the returned connection
    assert any('rollback' in con._con.session for con in pool._idle_cache)

    dedicated = pool.dedicated_connection()
    assert len(pool._idle_cache) >= 0
    dedicated.close()


def test_pooled_blocking():
    pool = PooledDB(pgdb, 0, 0, 0, 1, blocking=True)
    db1 = pool.connection()
    got = []

    def worker():
        db = pool.connection()
        got.append(db)
        db.close()

    thread = threading.Thread(target=worker)
    thread.start()
    db1.close()
    thread.join(timeout=5)
    assert len(got) == 1


def test_simple_pool_transparency():
    dbpool = simple_pooled_db.PooledDB(
        pgdb, 5, host='localhost', database='mydb', user='user')
    db = dbpool.connection()
    assert hasattr(db, 'cursor')
    assert hasattr(db, 'open_cursors')
    assert db.open_cursors == 0
    assert db.database == 'mydb'
    assert db.user == 'user'
    cursor = db.cursor()
    assert cursor is not None
    assert db.open_cursors == 1
    db.close()
    assert not hasattr(db, 'open_cursors')
    dbpool.connection().close()  # cycle through the queue
    for _ in range(3):
        dbpool.connection().close()
    db2 = dbpool.connection()
    assert db2.database == 'mydb'
    assert db2.open_cursors == 1  # inherits previous cursor state
    db2.close()
    assert dbpool.getConnection is not None

    pool = simple_pooled_db.PooledDB(pgdb, 5)
    db1 = pool.connection()
    db2 = pool.connection()
    assert db1 != db2
    cursors1 = [db1.cursor() for _ in range(5)]
    cursors2 = [db2.cursor() for _ in range(7)]
    assert db1.open_cursors == 5
    assert db2.open_cursors == 7
    for cursor in cursors1 + cursors2:
        cursor.close()
    db1.close()
    db2.close()


def test_steady_error_hierarchy():
    assert issubclass(SteadyDBError, Exception)
    assert issubclass(PersistentDBError, Exception)
