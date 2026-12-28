"""Integration tests with a real DB-API 2 module (sqlite3) and threads."""

import sqlite3
from threading import Thread

import pytest

from dbutils.persistent_db import PersistentDB
from dbutils.pooled_db import PooledDB
from dbutils.simple_pooled_db import PooledDB as SimplePooledDB
from dbutils.steady_db import connect


def test_steady_db_with_sqlite():
    db = connect(sqlite3, 100, database=':memory:')
    cursor = db.cursor()
    cursor.execute('create table test (value text)')
    cursor.execute('insert into test values (?)', ('hello',))
    db.commit()
    cursor.execute('select value from test')
    assert cursor.fetchone() == ('hello',)
    cursor.close()
    db.close()
    # transparently reopened after close (new in-memory database)
    cursor = db.cursor()
    cursor.execute('select 42')
    assert cursor.fetchone() == (42,)
    cursor.close()
    db.close()


def test_pooled_db_with_sqlite():
    pool = PooledDB(
        sqlite3, mincached=2, maxcached=5, maxconnections=5,
        blocking=True, database=':memory:', check_same_thread=False)
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute('create table test (value text)')
    cursor.execute("insert into test values ('hello')")
    db.commit()
    cursor.execute('select value from test')
    assert cursor.fetchall() == [('hello',)]
    cursor.close()
    db.close()


def test_pooled_db_threaded():
    pool = PooledDB(
        sqlite3, mincached=2, maxcached=4, maxconnections=4,
        blocking=True, database=':memory:', check_same_thread=False)
    errors = []

    def worker():
        try:
            for _i in range(25):
                db = pool.connection()
                cursor = db.cursor()
                cursor.execute('select 1 + 1')
                assert cursor.fetchone() == (2,)
                cursor.close()
                db.close()
        except Exception as error:  # noqa: BLE001
            errors.append(error)

    threads = [Thread(target=worker) for _i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert not errors
    assert pool._connections == 0
    assert len(pool._idle_cache) <= 4


def test_persistent_db_threaded():
    persist = PersistentDB(
        sqlite3, database=':memory:', check_same_thread=False)
    errors = []

    def worker():
        try:
            db = persist.connection()
            assert db is persist.connection()
            cursor = db.cursor()
            cursor.execute('select 1')
            assert cursor.fetchone() == (1,)
            cursor.close()
        except Exception as error:  # noqa: BLE001
            errors.append(error)

    threads = [Thread(target=worker) for _i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert not errors


def test_simple_pooled_db_threaded():
    pool = SimplePooledDB(
        sqlite3, 3, database=':memory:', check_same_thread=False)
    errors = []

    def worker():
        try:
            for _i in range(25):
                db = pool.connection()
                cursor = db.cursor()
                cursor.execute('select 1')
                assert cursor.fetchone() == (1,)
                cursor.close()
                db.close()
        except Exception as error:  # noqa: BLE001
            errors.append(error)

    threads = [Thread(target=worker) for _i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert not errors


@pytest.mark.skipif(
    sqlite3.threadsafety < 2, reason='needs connection level thread safety')
def test_shared_connections_with_sqlite():
    pool = PooledDB(
        sqlite3, 0, 0, 2, database=':memory:', check_same_thread=False)
    db1 = pool.connection()
    db2 = pool.connection()
    assert db1._con is db2._con
    db1.close()
    db2.close()
