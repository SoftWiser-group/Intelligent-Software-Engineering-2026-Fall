"""Tests for the SteadyDB module (spec nodes 3 and 8)."""

import pytest
from mock_db import make_pgdb

from dbutils.steady_db import (
    InvalidCursorError,
    SteadyDBConnection,
    SteadyDBCursor,
    SteadyDBError,
    connect,
)


@pytest.fixture
def pgdb():
    return make_pgdb()


def test_connect_initial_state(pgdb):
    db = connect(
        creator=pgdb, maxusage=10000,
        setsession=['set datestyle to german'], closeable=True)
    assert isinstance(db, SteadyDBConnection)
    assert db._con.valid is True
    assert db._con.open_cursors == 0
    assert db._con.num_uses == 0
    assert db._con.num_queries == 0
    assert db._usage == 0
    assert db._setsession_sql == ('set datestyle to german',)
    assert 'datestyle' in db._con.session


def test_cursor_and_usage_statistics(pgdb):
    db = connect(pgdb, maxusage=5)
    assert db._usage == 0
    assert db._con.open_cursors == 0
    assert db._con.num_uses == 0
    assert db._con.num_queries == 0
    assert db._con.session == []
    cursor = db.cursor()
    assert isinstance(cursor, SteadyDBCursor)
    assert db._con.open_cursors == 1
    cursor.execute('select test1')
    assert cursor.fetchone() == ('test1',)
    assert db._con.num_queries == 1
    assert db._usage == 1
    assert db._con.num_uses == 1
    cursor.execute('select test2')
    assert cursor.fetchone() == ('test2',)
    assert db._con.num_queries == 2
    assert db._usage == 2
    assert db._con.num_uses == 2
    cursor2 = db.cursor()
    assert db._con.open_cursors == 2
    cursor.close()
    assert db._con.open_cursors == 1
    cursor2.close()
    assert db._con.open_cursors == 0
    cursor = db.cursor()
    cursor.execute('set datestyle to german')
    assert 'datestyle' in db._con.session
    db.commit()
    assert 'commit' in db._con.session


def test_maxusage(pgdb):
    db = connect(pgdb, maxusage=5)
    for i in range(10):
        cursor = db.cursor()
        cursor.execute(f'select test{i}')
        cursor.close()
        assert db._usage == i % 5 + 1


def test_transaction(pgdb):
    db = connect(pgdb)
    db.begin()
    assert db._transaction is True
    assert 'begin' in db._con.session
    cursor = db.cursor()
    cursor.execute("insert into users values ('John', 'Doe')")
    db.commit()
    assert db._transaction is False
    assert 'commit' in db._con.session
    db.begin()
    db.rollback()
    assert 'rollback' in db._con.session


def test_context_manager(pgdb):
    db = connect(pgdb)
    with db as con:
        assert con is db
        con.cursor().execute('select test')
    assert 'commit' in db._con.session


def test_close_and_reconnect(pgdb):
    db = connect(pgdb)
    db.close()
    assert db._con.valid is False
    cursor = db.cursor()  # automatically reconnects
    assert db._con.valid is True
    cursor.execute('select test')
    assert cursor.fetchone() == ('test',)
    cursor.close()


def test_not_closeable(pgdb):
    db = connect(pgdb, closeable=False)
    db.close()
    assert db._con.valid is True


def test_failover(pgdb):
    db = connect(pgdb, failures=(pgdb.OperationalError,))
    cursor = db.cursor()
    db._con.fail_next = True
    cursor.execute('select test')
    assert cursor.fetchone() == ('test',)
    assert db._con.valid is True


def test_ping_check(pgdb):
    db = connect(pgdb, ping=7)
    con = db._con
    con.valid = False
    db._ping_check()
    assert db._con is not con
    assert db._con.valid is True


def test_errors():
    assert issubclass(InvalidCursorError, SteadyDBError)
    assert issubclass(SteadyDBError, Exception)
