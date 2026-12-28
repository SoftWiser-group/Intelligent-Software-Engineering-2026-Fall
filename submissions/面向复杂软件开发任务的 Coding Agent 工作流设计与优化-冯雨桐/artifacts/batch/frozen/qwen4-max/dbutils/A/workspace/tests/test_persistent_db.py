"""Tests for the PersistentDB module (spec nodes 2, 6 and 7)."""

from queue import Queue
from threading import Thread

import pytest
from mock_db import make_pgdb

from dbutils.persistent_db import (
    NotSupportedError,
    PersistentDB,
    PersistentDBError,
    local,
)


@pytest.fixture
def pgdb():
    return make_pgdb()


def test_thread_affinity(pgdb):
    persist = PersistentDB(
        creator=pgdb, maxusage=1000,
        setsession=['set timezone to UTC'], database='mydb')
    db1 = persist.connection()
    db2 = persist.connection()
    assert db1 == db2
    cursor = db1.cursor()
    cursor.execute('select test')
    assert cursor.fetchone() == ('test',)
    cursor.close()
    assert db1._usage == 1
    assert db1._con.num_uses == 1
    assert db1._con.num_queries == 1
    assert db1._setsession_sql == ('set timezone to UTC',)
    assert 'timezone' in db1._con.session
    db1.close()  # ignored
    assert db1._con.valid is True
    assert persist.connection() is db1


def test_different_threads_get_different_connections(pgdb):
    persist = PersistentDB(pgdb)
    db_main = persist.connection()
    results = Queue()

    def worker():
        db = persist.connection()
        results.put(db)

    thread = Thread(target=worker)
    thread.start()
    thread.join()
    db_other = results.get()
    assert db_other is not db_main
    assert db_other._con is not db_main._con


def test_worker_thread_queries(pgdb):
    persist = PersistentDB(pgdb)
    query_queue = Queue(1)
    result_queue = Queue(1)

    def run_queries():
        db = persist.connection()
        while True:
            q = query_queue.get(timeout=5)
            if not q:
                break
            cursor = db.cursor()
            cursor.execute(q)
            result = cursor.fetchone()
            cursor.close()
            result_queue.put(f'result: {result}')

    thread = Thread(target=run_queries)
    thread.start()
    query_queue.put('select test')
    result = result_queue.get(timeout=5)
    assert 'result:' in result
    query_queue.put(None)
    thread.join()
    db1 = persist.connection()
    db2 = persist.connection()
    assert db1 == db2


def test_steady_and_dedicated_connection(pgdb):
    persist = PersistentDB(pgdb)
    steady = persist.steady_connection()
    assert steady is not persist.connection()
    assert persist.dedicated_connection() is persist.connection()


def test_threadlocal_parameter(pgdb):
    class MyLocal(local):
        pass

    persist = PersistentDB(pgdb, threadlocal=MyLocal)
    assert isinstance(persist.thread, MyLocal)
    instance = MyLocal()
    persist = PersistentDB(pgdb, threadlocal=instance)
    assert persist.thread is instance


def test_error_recovery(pgdb):
    persist = PersistentDB(pgdb, failures=(pgdb.OperationalError,))
    db = persist.connection()
    db._con.valid = False
    cursor = db.cursor()  # automatically creates a new connection
    assert db._con.valid is True
    cursor.execute('select test')
    assert cursor.fetchone() == ('test',)


def test_not_supported():
    pgdb = make_pgdb(threadsafety=0)
    with pytest.raises(NotSupportedError):
        PersistentDB(pgdb)
    assert issubclass(NotSupportedError, PersistentDBError)
