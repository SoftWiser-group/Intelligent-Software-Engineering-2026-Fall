"""Regression tests for the final repair pass (review fixes 1-3)."""

import sys

import pytest

from dbutils import simple_pooled_db, simple_pooled_pg
from dbutils.persistent_db import PersistentDB
from dbutils.pooled_pg import PooledPg
from dbutils.steady_pg import SteadyPgConnection, SteadyPgCursor

from . import mock_dbapi as pgdb
from . import mock_pg


@pytest.fixture(autouse=True)
def pg_module(monkeypatch):
    monkeypatch.setitem(sys.modules, 'pg', mock_pg)


def test_simple_pool_lifo_inherits_cursor_state():
    pool = simple_pooled_db.PooledDB(pgdb, 5, database='mydb', user='user')
    d1 = pool.connection()
    d1.cursor()  # leave a cursor open
    assert d1.open_cursors == 1
    d1.close()
    d2 = pool.connection()
    assert d2.open_cursors == 1  # inherits leftover cursor state (LIFO)
    assert d2.database == 'mydb'
    d2.close()


def test_simple_pool_blocking_still_works():
    import threading
    pool = simple_pooled_db.PooledDB(pgdb, 1)
    d1 = pool.connection()
    got = []

    def worker():
        db = pool.connection()
        got.append(db)
        db.close()

    thread = threading.Thread(target=worker)
    thread.start()
    d1.close()
    thread.join(timeout=5)
    assert len(got) == 1


def test_simple_pooled_pg_lifo():
    pool = simple_pooled_pg.PooledPg(3, dbname='mydb')
    d1 = pool.connection()
    d1.query('select test')
    assert d1.num_queries == 1
    d1.close()
    d2 = pool.connection()
    assert d2.num_queries == 1  # same connection reused (LIFO)
    d2.close()


def test_pingless_driver_no_phantom_usage():
    class PinglessConnection(pgdb.Connection):
        @property
        def ping(self):
            raise AttributeError('ping')

    def creator(**kwargs):
        return PinglessConnection(**kwargs)

    persist = PersistentDB(
        creator, 1000, setsession=['set timezone to UTC'], ping=2,
        closeable=False)
    db = persist.connection()
    cursor = db.cursor()  # ping=2 triggers a liveness check
    cursor.execute('select * from users')
    cursor.fetchone()
    cursor.close()
    assert db._usage == 1
    assert db._con.num_uses == 1
    assert db._con.num_queries == 1


def test_steady_pg_dbapi2_cursor():
    con = SteadyPgConnection(dbname='testdb')
    cur = con.cursor()
    assert isinstance(cur, SteadyPgCursor)
    cur.execute('select test')
    assert cur.fetchone() == ('test',)
    assert cur.fetchone() is None
    cur.execute('select %s', ('hello',))
    assert cur.fetchall() == [("'hello'",)]
    cur.close()
    con.close()


def test_pooled_pg_dbapi2_cursor():
    pool = PooledPg(1, 2, dbname='testdb')
    con = pool.connection()
    cur = con.cursor()  # must not raise AttributeError
    cur.execute('select test')
    assert cur.fetchone() == ('test',)
    cur.close()
    con.close()
    # shared connections expose the cursor interface as well
    pool = PooledPg(0, 0, 1, dbname='testdb')
    con = pool.connection()
    cur = con.cursor()
    cur.execute('select test')
    assert cur.fetchall() == [('test',)]
    cur.close()
    con.close()
