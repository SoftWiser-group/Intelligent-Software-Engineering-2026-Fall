"""Check recovery, usage limits and transaction behavior through the public API."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from dbutils import PersistentDB, connect


def test_existing_cursor_recovers_and_replays_session(driver):
    con = connect(driver, maxusage=2, setsession=['set timezone to UTC'], ping=0)
    first = con._con
    with con.cursor() as cursor:
        for number in range(3):
            assert cursor.execute('select', (number,)).fetchone() == (number,)
        assert not first.valid
        assert first.open_cursors == 0
        assert con._usage == con.num_queries == 1
        assert con.session == ['timezone']
        con._con.valid = False
        assert cursor.execute('select', (4,)).fetchone() == (4,)
        assert con.valid
    assert con.open_cursors == 0
    con.close()
    assert not con.valid
    assert con.cursor().execute('select').fetchone() == ('select',)
    con.close()


def test_transaction_prevents_replay_and_replacement(driver):
    con = connect(driver, maxusage=1)
    with con:
        with con.cursor() as cursor:
            cursor.execute('first')
            cursor.execute('second')
            assert len(driver.connections) == 1
    assert con.session == ['begin', 'commit']
    with pytest.raises(ValueError, match='cancel'):
        with con:
            raise ValueError('cancel')
    assert con.session == ['begin', 'rollback']
    con.begin()
    con._con.valid = False
    with pytest.raises(driver.OperationalError):
        con.cursor()
    with pytest.raises(driver.OperationalError):
        con.rollback()
    assert len(driver.connections) == 2
    con.cursor().close()
    assert len(driver.connections) == 3


def test_ping_mask_checks_the_configured_events(driver):
    persist = PersistentDB(driver, ping=1 | 4)
    con = persist.connection()
    cursor = con.cursor()
    assert con.pings == 0
    assert persist.connection() is con
    cursor.execute('select')
    assert con.pings == 2
    cursor.close()
    persist.close()


def test_persistent_connections_are_thread_local(driver):
    persist = PersistentDB(driver, closeable=True, database='local')
    con = persist.connection()
    con.close()
    assert not con.valid
    assert persist.connection() is con
    assert con.valid

    def worker():
        first = persist.connection()
        assert first is persist.connection()
        persist.close()
        return first

    with ThreadPoolExecutor(max_workers=1) as threads:
        other = threads.submit(worker).result(2)
    assert con is not other
    assert con.valid and not other.valid
    assert persist.steady_connection() is not con
    assert persist.dedicated_connection() is con
    persist.close()


def test_sqlite_context_and_closed_driver_connection():
    con = connect(sqlite3, database=':memory:')
    with con:
        con.cursor().execute('CREATE TABLE test (value)')
    with pytest.raises(RuntimeError, match='cancel'):
        with con:
            con.cursor().execute('INSERT INTO test VALUES (3)')
            raise RuntimeError('cancel')
    assert con.cursor().execute('SELECT * FROM test').fetchall() == []
    previous = con._con
    with pytest.raises(sqlite3.OperationalError, match='no such table'):
        con.cursor().execute('SELECT * FROM missing_table')
    assert con._con is previous
    con._con.close()
    assert con.cursor().execute('SELECT 1').fetchone() == (1,)
    con.close()
