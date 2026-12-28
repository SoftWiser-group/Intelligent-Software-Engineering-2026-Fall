"""Run a dedicated DB-API transaction with a temporary SQLite database."""

import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

from dbutils import PooledDB, TooManyConnectionsError


def main():
    with TemporaryDirectory() as directory:
        pool = PooledDB(sqlite3, mincached=2, maxcached=4, maxconnections=8,
                        blocking=True, database=str(Path(directory) / 'events.sqlite'),
                        check_same_thread=False, timeout=5)
        try:
            with pool.dedicated_connection(timeout=2) as db, db.cursor() as cursor:
                db.begin()
                cursor.execute('CREATE TABLE events (name TEXT)')
                cursor.executemany('INSERT INTO events VALUES (?)', [('started',), ('ready',)])
                db.commit()
                cursor.execute('SELECT name FROM events ORDER BY rowid')
                print(cursor.fetchall())
        except TooManyConnectionsError as error:
            print(error)
        finally:
            pool.close()


if __name__ == '__main__':
    main()
