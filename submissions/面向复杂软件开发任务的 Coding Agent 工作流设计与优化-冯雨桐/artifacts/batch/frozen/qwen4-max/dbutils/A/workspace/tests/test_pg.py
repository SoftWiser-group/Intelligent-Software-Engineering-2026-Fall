"""Tests for the PostgreSQL specific modules (spec node 5)."""

import sys

import pytest
from mock_db import make_pg, make_pgdb

from dbutils.persistent_pg import PersistentPg
from dbutils.pooled_pg import (
    InvalidConnectionError,
    PooledPg,
    PooledPgError,
    TooManyConnectionsError,
)
from dbutils.simple_pooled_pg import PooledPg as SimplePooledPg
from dbutils.steady_pg import SteadyPgConnection


@pytest.fixture
def pg(monkeypatch):
    mod = make_pg()
    monkeypatch.setitem(sys.modules, 'pg', mod)
    return mod


@pytest.fixture
def pgdb(monkeypatch):
    mod = make_pgdb()
    monkeypatch.setitem(sys.modules, 'pgdb', mod)
    return mod


def test_steady_pg(pg):
    db = SteadyPgConnection(
        maxusage=10, setsession=['set timezone to UTC'], closeable=True,
        dbname='testdb', user='testuser')
    assert db.db.status is True
    assert db.db.valid is True
    assert db.num_queries == 0
    assert tuple(db.session) == ('timezone',)
    for i in range(3):
        result = db.query(f'select test{i}')
        assert result == f'test{i}'
        assert db.num_queries == i + 1
    assert db._usage == 3
    db.begin()
    assert 'begin' in db.session
    db.query('select test')
    db.commit()
    assert 'commit' in db.session
    db.reopen()
    assert db._usage == 0
    assert db.num_queries == 0
    db.close()
    try:
        status = db.db.status
    except AttributeError:
        status = False
    assert not status
    result = db.query('select test1')  # automatic reconnection
    assert result == 'test1'
    assert db._usage == 1


def test_steady_pg_maxusage(pg):
    db = SteadyPgConnection(maxusage=3)
    for i in range(9):
        db.query(f'select test{i}')
        assert db._usage == i % 3 + 1


def test_steady_pg_failover(pg):
    db = SteadyPgConnection()
    db.db.fail_next = True
    assert db.query('select test') == 'test'
    assert db.db.status is True


def test_steady_pg_misc(pg):
    db = SteadyPgConnection(closeable=False)
    db.close()  # ignored
    assert db.db.status is True
    db.begin()
    db.end()
    assert 'end' in db.session
    db.begin()
    db.rollback()
    assert 'rollback' in db.session
    assert db.get_tables() == ['users']
    db.reset()
    assert db.session == []


def test_persistent_pg(pgdb):
    persist = PersistentPg(1000, ['set timezone to UTC'], database='mydb')
    db1 = persist.connection()
    db2 = persist.connection()
    assert db1 is db2
    cursor = db1.cursor()
    cursor.execute('select test')
    assert cursor.fetchone() == ('test',)
    cursor.close()
    db1.close()
    assert db1._con.valid is True
    assert persist.dedicated_connection() is db1
    assert persist.steady_connection() is not db1


def test_pooled_pg(pgdb):
    pool = PooledPg(2, 5, 3, 10, database='mydb')
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute('select test')
    assert cursor.fetchall() == [('test',)]
    cursor.close()
    db.close()
    dedicated = pool.dedicated_connection()
    dedicated.close()
    assert issubclass(InvalidConnectionError, PooledPgError)
    assert issubclass(TooManyConnectionsError, PooledPgError)
    pool = PooledPg(0, 0, 0, 1)
    db1 = pool.connection()
    with pytest.raises(TooManyConnectionsError):
        pool.connection()
    db1.close()


def test_simple_pooled_pg(pgdb):
    pool = SimplePooledPg(2, database='mydb')
    db = pool.connection()
    assert db.database == 'mydb'
    cursor = db.cursor()
    cursor.execute('select test')
    assert cursor.fetchone() == ('test',)
    cursor.close()
    db.close()
    db2 = pool.getConnection()
    db2.close()
