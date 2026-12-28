"""Basic usage examples for DBUtils.

Run with: python examples/basic_usage.py

Uses the sqlite3 module from the standard library, so no external
database is needed.  Replace `sqlite3` with any DB-API 2 module
(e.g. pgdb, pymysql, psycopg2) to use a real database server.
"""

import sqlite3

from dbutils.persistent_db import PersistentDB
from dbutils.pooled_db import PooledDB
from dbutils.simple_pooled_db import PooledDB as SimplePooledDB
from dbutils.steady_db import connect


def steady_db_example():
    """A hardened connection that reconnects transparently."""
    print('--- SteadyDB ---')
    db = connect(sqlite3, 1000, database=':memory:')
    cursor = db.cursor()
    cursor.execute('create table users (name text)')
    cursor.execute("insert into users values ('John')")
    db.commit()
    cursor.execute('select * from users')
    print('users:', cursor.fetchall())
    cursor.close()
    db.close()  # will be reopened transparently on the next use
    cursor = db.cursor()
    cursor.execute('select 42')
    print('after reconnect:', cursor.fetchone())
    cursor.close()
    db.close()


def persistent_db_example():
    """Thread-affinity connections: one connection per thread."""
    print('--- PersistentDB ---')
    persist = PersistentDB(sqlite3, 1000, database=':memory:')
    db = persist.connection()
    assert db is persist.connection()  # same thread, same connection
    cursor = db.cursor()
    cursor.execute('select 1')
    print('result:', cursor.fetchone())
    cursor.close()
    db.close()  # silently ignored, the connection stays open


def pooled_db_example():
    """A full-featured connection pool."""
    print('--- PooledDB ---')
    pool = PooledDB(
        sqlite3, mincached=2, maxcached=5, maxconnections=10,
        blocking=True, database=':memory:', check_same_thread=False)
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute('select * from (select 1 union select 2)')
    print('rows:', cursor.fetchall())
    cursor.close()
    db.close()  # return the connection to the pool
    print('idle connections:', len(pool._idle_cache))


def simple_pooled_db_example():
    """A lightweight pool with a transparent interface."""
    print('--- SimplePooledDB ---')
    dbpool = SimplePooledDB(
        sqlite3, 5, database=':memory:', check_same_thread=False)
    db = dbpool.connection()
    cursor = db.cursor()
    cursor.execute('select 1')
    print('result:', cursor.fetchone())
    cursor.close()
    db.close()  # automatically returned to the pool


if __name__ == '__main__':
    steady_db_example()
    persistent_db_example()
    pooled_db_example()
    simple_pooled_db_example()
    print('All basic examples finished successfully.')
