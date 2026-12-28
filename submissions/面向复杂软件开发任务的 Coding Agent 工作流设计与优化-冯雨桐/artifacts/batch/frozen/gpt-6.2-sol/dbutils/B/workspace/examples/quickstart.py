"""Exercise the core DB-API managers against an in-memory SQLite database."""

import sqlite3
from contextlib import closing

from dbutils import PersistentDB, PooledDB, SimplePooledDB, connect


def main():
    pool = PooledDB(sqlite3, mincached=1, maxconnections=2, database=':memory:')
    try:
        with pool.dedicated_connection() as con, con.cursor() as cursor:
            con.begin()
            cursor.execute('CREATE TABLE jobs (name TEXT)')
            cursor.execute('INSERT INTO jobs VALUES (?)', ('refresh',))
            con.commit()
        with pool.connection() as con, con.cursor() as cursor:
            assert cursor.execute('SELECT name FROM jobs').fetchone() == ('refresh',)
    finally:
        pool.close()

    persist = PersistentDB(sqlite3, closeable=True, database=':memory:')
    con = persist.connection()
    try:
        assert con is persist.dedicated_connection()
        with con, con.cursor() as cursor:
            assert cursor.execute('SELECT 1').fetchone() == (1,)
    finally:
        con.close()

    with closing(connect(sqlite3, maxusage=2, database=':memory:')) as con:
        with con.cursor() as cursor:
            assert cursor.execute('SELECT 2').fetchone() == (2,)
        con.close()
        with con.cursor() as cursor:
            assert cursor.execute('SELECT 3').fetchone() == (3,)

    with closing(SimplePooledDB(sqlite3, 1, database=':memory:')) as simple:
        with simple.getConnection() as con, closing(con.cursor()) as cursor:
            assert cursor.execute('SELECT 4').fetchone() == (4,)

    print('Core connection examples passed')


if __name__ == '__main__':
    main()
