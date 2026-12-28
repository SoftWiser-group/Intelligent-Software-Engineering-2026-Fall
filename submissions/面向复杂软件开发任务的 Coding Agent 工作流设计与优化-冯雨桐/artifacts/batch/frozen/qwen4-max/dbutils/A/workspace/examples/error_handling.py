"""Error handling and automatic recovery examples for DBUtils.

Run with: python examples/error_handling.py
"""

import sqlite3

from dbutils.persistent_db import PersistentDB, PersistentDBError
from dbutils.pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    TooManyConnectionsError,
)
from dbutils.steady_db import SteadyDBError, connect


def exception_hierarchy():
    """All custom exceptions derive from a module specific base error."""
    assert issubclass(NotSupportedError, PooledDBError)
    assert issubclass(InvalidConnectionError, PooledDBError)
    assert issubclass(TooManyConnectionsError, PooledDBError)
    assert issubclass(PersistentDBError, Exception)
    assert issubclass(SteadyDBError, Exception)
    print('exception hierarchy OK')


def connection_limit():
    """Handle the case when the pool is exhausted."""
    pool = PooledDB(
        sqlite3, 0, 0, 0, 1, blocking=False,
        database=':memory:', check_same_thread=False)
    db1 = pool.connection()
    try:
        pool.connection()
    except TooManyConnectionsError:
        print('pool exhausted - got TooManyConnectionsError as expected')
    db1.close()
    db2 = pool.connection()  # now possible again
    db2.close()


def automatic_recovery():
    """Connections are reopened transparently after a database restart."""
    db = connect(sqlite3, database=':memory:')
    db.close()  # simulate a lost connection
    cursor = db.cursor()  # automatically reconnects
    cursor.execute('select 1')
    print('after automatic reconnect:', cursor.fetchone())
    cursor.close()
    db.close()

    persist = PersistentDB(
        sqlite3, failures=(sqlite3.OperationalError,),
        database=':memory:', check_same_thread=False)
    db = persist.connection()
    db._con.close()  # simulate a connection loss
    cursor = db.cursor()  # a new connection is created automatically
    cursor.execute('select 1')
    print('persistent reconnect:', cursor.fetchone())
    cursor.close()


def transaction_error_handling():
    """Roll back a transaction when an error happens."""
    db = connect(sqlite3, database=':memory:')
    cursor = db.cursor()
    cursor.execute('create table users (first text, last text)')
    db.begin()
    try:
        cursor.execute("insert into users values ('John', 'Doe')")
        raise RuntimeError('something went wrong')
    except RuntimeError:
        db.rollback()
        print('transaction rolled back')
    cursor.execute('select count(*) from users')
    print('rows after rollback:', cursor.fetchone()[0])
    cursor.close()
    db.close()


if __name__ == '__main__':
    exception_hierarchy()
    connection_limit()
    automatic_recovery()
    transaction_error_handling()
    print('All error handling examples finished successfully.')
