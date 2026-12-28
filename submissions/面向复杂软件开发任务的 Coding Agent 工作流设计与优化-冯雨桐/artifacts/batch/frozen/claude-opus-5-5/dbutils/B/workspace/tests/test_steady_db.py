"""Tests for the SteadyDB module."""

import pytest

from dbutils.steady_db import SteadyDBConnection, SteadyDBCursor
from dbutils.steady_db import connect as steady_db_connect

from .mock_db import dbapi  # noqa: F401


def test_connect_and_statistics(dbapi):  # noqa: F811
    db = steady_db_connect(dbapi, 0, None, None, 1, True, 'mydb', user='u')
    assert isinstance(db, SteadyDBConnection)
    assert db._con.valid is True
    assert db._con.database == 'mydb' and db._con.user == 'u'
    assert db._usage == 0
    assert db._con.open_cursors == 0
    assert db._con.session == []
    cursor = db.cursor()
    assert isinstance(cursor, SteadyDBCursor)
    assert db._con.open_cursors == 1
    cursor.execute('select users')
    assert cursor.fetchone() == 'users'
    assert db._usage == 1
    assert db._con.num_uses == 1 and db._con.num_queries == 1
    cursor2 = db.cursor()
    assert db._con.open_cursors == 2
    cursor.close()
    cursor2.close()
    assert db._con.open_cursors == 0
    assert db.threadsafety() == 2
    assert db.dbapi() is dbapi


def test_creator_function(dbapi):  # noqa: F811
    def creator():
        return dbapi.connect('func')
    db = steady_db_connect(creator)
    assert db._con.database == 'func'
    assert db._failures == (
        dbapi.OperationalError, dbapi.InterfaceError, dbapi.InternalError)


def test_close_and_reopen(dbapi):  # noqa: F811
    db = steady_db_connect(dbapi)
    db.close()
    assert db._con.valid is False
    cursor = db.cursor()
    assert db._con.valid is True
    cursor.execute('select test')
    assert cursor.fetchone() == 'test'


def test_not_closeable(dbapi):  # noqa: F811
    db = steady_db_connect(dbapi, closeable=False)
    db.close()
    assert db._con.valid is True
    db._close()
    assert db._con.valid is False


def test_maxusage_and_setsession(dbapi):  # noqa: F811
    db = steady_db_connect(dbapi, 3, ['set datestyle'])
    assert db._setsession_sql == ['set datestyle']
    assert db._con.session == ['datestyle']
    usages = []
    for i in range(7):
        cursor = db.cursor()
        cursor.execute(f'select {i}')
        assert cursor.fetchone() == str(i)
        cursor.close()
        usages.append(db._usage)
        assert db._con.session == ['datestyle']
        assert db._con.num_queries == db._usage
    assert usages == [1, 2, 3, 1, 2, 3, 1]


def test_lost_connection_outside_transaction(dbapi):  # noqa: F811
    db = steady_db_connect(dbapi)
    cursor = db.cursor()
    db._con.valid = False  # simulate a lost connection
    cursor.execute('select test')
    assert cursor.fetchone() == 'test'
    assert db._con.valid is True


def test_lost_connection_inside_transaction(dbapi):  # noqa: F811
    db = steady_db_connect(dbapi)
    db.begin()
    cursor = db.cursor()
    db._con.valid = False
    with pytest.raises(dbapi.InternalError):
        cursor.execute('select test')
    # the connection has been replaced, but the error was raised
    assert db._con.valid is True
    db.rollback()
    cursor = db.cursor()
    cursor.execute('select test')
    assert cursor.fetchone() == 'test'


def test_context_manager(dbapi):  # noqa: F811
    db = steady_db_connect(dbapi)
    with db as con:
        con.cursor().execute('select test')
    assert db._con.session == ['commit']
    with pytest.raises(ValueError), db:
        raise ValueError
    assert db._con.session == ['commit', 'rollback']
    with db.cursor() as cursor:
        assert db._con.open_cursors == 1
        cursor.execute('select test')
    assert db._con.open_cursors == 0


def test_ping_check(dbapi):  # noqa: F811
    con = dbapi.Connection
    con.has_ping = True
    db = steady_db_connect(dbapi, ping=7)
    assert db._ping_check() is True
    db._con.valid = False
    assert db._ping_check() is True  # reconnected
    assert db._con.valid is True
    db = steady_db_connect(dbapi, ping=0)
    db._con.valid = False
    assert db._ping_check() is None
    con.has_ping = False
    db = steady_db_connect(dbapi, ping=1)
    assert db._ping_check() is None  # ping() not supported
    assert db._ping == 0


def test_ping_on_cursor(dbapi):  # noqa: F811
    dbapi.Connection.has_ping = True
    db = steady_db_connect(dbapi, ping=2)
    db._con.valid = False
    db.cursor().execute('select test')
    assert db._con.valid is True


def test_sizes_are_replayed(dbapi):  # noqa: F811
    db = steady_db_connect(dbapi)
    cursor = db.cursor()
    cursor.setinputsizes([3, 4])
    cursor.setoutputsize(7, 1)
    cursor.execute('get sizes')
    assert cursor.fetchone() == ([3, 4], {1: 7})
