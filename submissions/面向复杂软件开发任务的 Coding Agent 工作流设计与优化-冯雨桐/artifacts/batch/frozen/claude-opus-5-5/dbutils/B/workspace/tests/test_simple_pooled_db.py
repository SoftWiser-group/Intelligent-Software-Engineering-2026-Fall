"""Tests for the SimplePooledDB module."""

from queue import Empty, Queue
from threading import Thread

import pytest

from dbutils import simple_pooled_db

from .mock_db import dbapi  # noqa: F401


@pytest.mark.parametrize('threadsafety', [None, 0])
def test_not_supported(dbapi, threadsafety):  # noqa: F811
    dbapi.threadsafety = threadsafety
    with pytest.raises(simple_pooled_db.NotSupportedError):
        simple_pooled_db.PooledDB(dbapi, 1)


@pytest.mark.parametrize('threadsafety', [1, 2, 3])
def test_single_connection(dbapi, threadsafety):  # noqa: F811
    dbapi.threadsafety = threadsafety
    pool = simple_pooled_db.PooledDB(dbapi, 1, 'mydb', user='user')
    db = pool.connection()
    assert db.open_cursors == 0
    assert db.database == 'mydb' and db.user == 'user'
    cursor = db.cursor()
    assert cursor is not None
    assert db.open_cursors == 1
    del cursor
    db.close()
    assert not hasattr(db, 'open_cursors')
    db = pool.getConnection()
    assert db.database == 'mydb'
    db.close()


def test_shared_round_robin(dbapi):  # noqa: F811
    pool = simple_pooled_db.PooledDB(dbapi, 2)
    db1, db2, db3 = pool.connection(), pool.connection(), pool.connection()
    assert db1._con is not db2._con
    assert db3._con is db1._con
    cursors1 = [db1.cursor() for _ in range(5)]
    cursors2 = [db2.cursor() for _ in range(7)]
    assert db1.open_cursors == 5 and db2.open_cursors == 7
    del cursors1, cursors2


def test_queue_blocks_when_exhausted(dbapi):  # noqa: F811
    dbapi.threadsafety = 1
    pool = simple_pooled_db.PooledDB(dbapi, 1)
    db = pool.connection()
    result = Queue()

    def worker():
        result.put(pool.connection())

    thread = Thread(target=worker, daemon=True)
    thread.start()
    with pytest.raises(Empty):
        result.get(timeout=0.2)
    con = db._con
    db.close()
    db2 = result.get(timeout=2)
    assert db2._con is con
    thread.join(1)
