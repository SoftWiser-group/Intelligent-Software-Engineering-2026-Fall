"""Tests for the PersistentDB module."""

from queue import Queue
from threading import Thread

import pytest

from dbutils.persistent_db import NotSupportedError, PersistentDB, local

from .mock_db import dbapi  # noqa: F401


def test_not_threadsafe(dbapi):  # noqa: F811
    dbapi.threadsafety = 0
    with pytest.raises(NotSupportedError, match='not thread-safe'):
        PersistentDB(dbapi)


def test_thread_affinity(dbapi):  # noqa: F811
    persist = PersistentDB(dbapi, 1000, ['set timezone'])
    assert isinstance(persist.thread, local)
    db1 = persist.connection()
    db2 = persist.dedicated_connection()
    assert db1 is db2
    assert db1._setsession_sql == ['set timezone']
    assert 'timezone' in db1._con.session
    cursor = db1.cursor()
    cursor.execute('select test')
    assert cursor.fetchone() == 'test'
    cursor.close()
    assert db1._usage == 1
    # num_uses also counts the setsession statement
    assert db1._con.num_uses == 2 and db1._con.num_queries == 1
    db1.close()  # ignored by default
    assert db1._con.valid is True

    others = Queue()

    def worker():
        others.put(persist.connection())

    thread = Thread(target=worker)
    thread.start()
    thread.join()
    other = others.get(timeout=1)
    assert other is not db1


def test_threads_run_queries(dbapi):  # noqa: F811
    persist = PersistentDB(dbapi)
    queries, results = Queue(), Queue()

    def run_queries():
        db = persist.connection()
        while True:
            q = queries.get(timeout=1)
            if not q:
                break
            cursor = db.cursor()
            cursor.execute(q)
            results.put(f'{id(db)}: {cursor.fetchone()}')
            cursor.close()

    threads = [Thread(target=run_queries) for _ in range(3)]
    for t in threads:
        t.start()
    for i in range(6):
        queries.put(f'select {i}')
    for _ in threads:
        queries.put(None)
    for t in threads:
        t.join()
    got = sorted(results.get().split(': ')[1] for _ in range(6))
    assert got == [str(i) for i in range(6)]


def test_closeable_and_reopen(dbapi):  # noqa: F811
    persist = PersistentDB(dbapi, closeable=True)
    db = persist.connection()
    db.close()
    assert db._con.valid is False
    cursor = db.cursor()  # reopens
    assert db._con.valid is True
    cursor.close()


def test_failover_after_lost_connection(dbapi):  # noqa: F811
    persist = PersistentDB(dbapi, failures=(dbapi.InternalError,))
    db = persist.connection()
    cursor = db.cursor()
    db._con.valid = False
    cursor.execute('select test')
    assert cursor.fetchone() == 'test'
    assert db._con.valid is True


def test_steady_connection_is_not_persistent(dbapi):  # noqa: F811
    persist = PersistentDB(dbapi)
    assert persist.steady_connection() is not persist.steady_connection()


def test_custom_threadlocal(dbapi):  # noqa: F811
    class MyLocal:
        pass
    persist = PersistentDB(dbapi, threadlocal=MyLocal)
    assert isinstance(persist.thread, MyLocal)
    assert persist.connection() is persist.connection()
