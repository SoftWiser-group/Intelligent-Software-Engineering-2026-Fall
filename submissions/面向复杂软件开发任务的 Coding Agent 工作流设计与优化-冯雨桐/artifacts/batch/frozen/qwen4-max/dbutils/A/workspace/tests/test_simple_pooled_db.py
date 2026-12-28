"""Tests for the SimplePooledDB module (spec node 4)."""

import pytest
from mock_db import make_pgdb

from dbutils.simple_pooled_db import NotSupportedError, PooledDB


@pytest.fixture
def pgdb():
    return make_pgdb()


def test_simple_pool(pgdb):
    dbpool = PooledDB(
        dbapi=pgdb, maxconnections=5,
        host='localhost', database='mydb', user='user')
    db = dbpool.connection()
    assert hasattr(db, 'cursor')
    assert hasattr(db, 'open_cursors')
    assert db.open_cursors == 0
    assert db.database == 'mydb'
    assert db.user == 'user'
    cursor = db.cursor()
    assert cursor is not None
    assert db.open_cursors == 1
    cursor.execute('select test')
    assert cursor.fetchone() == ('test',)
    db.close()  # automatically returns to the pool
    assert not hasattr(db, 'open_cursors')
    db2 = dbpool.connection()
    assert db2.database == 'mydb'
    assert db2.user == 'user'
    assert db2.open_cursors == 1  # inherits the previous cursor state
    db2.close()


def test_multiple_connections(pgdb):
    dbpool = PooledDB(pgdb, 5)
    db1 = dbpool.connection()
    db2 = dbpool.connection()
    assert db1 != db2
    cursors1 = [db1.cursor() for _ in range(5)]
    cursors2 = [db2.cursor() for _ in range(7)]
    assert db1.open_cursors == 5
    assert db2.open_cursors == 7
    for cursor in cursors1 + cursors2:
        cursor.close()
    assert db1.open_cursors == 0
    assert db2.open_cursors == 0
    db1.close()
    db2.close()


def test_get_connection_alias(pgdb):
    dbpool = PooledDB(pgdb, 1)
    db = dbpool.getConnection()
    assert hasattr(db, 'cursor')
    db.close()


def test_not_thread_safe():
    pgdb = make_pgdb(threadsafety=0)
    with pytest.raises(NotSupportedError):
        PooledDB(pgdb, 1)
