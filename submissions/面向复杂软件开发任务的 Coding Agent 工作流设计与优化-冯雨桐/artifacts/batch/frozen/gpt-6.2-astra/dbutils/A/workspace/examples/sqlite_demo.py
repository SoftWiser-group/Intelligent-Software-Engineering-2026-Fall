"""Run with python -m examples.sqlite_demo from the project directory."""
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from dbutils import PersistentDB, PooledDB, SimplePooledDB, TooManyConnectionsError, connect


def main(directory):
    path = Path(directory) / 'readings.sqlite'
    db = connect(sqlite3, maxusage=50, setsession=['pragma foreign_keys=on'], database=path)
    with db:
        with db.cursor() as cur:
            cur.execute('create table reading (sensor text, value int)')
            cur.executemany('insert into reading values (?, ?)', [('north', 12), ('south', 19)])
    db.close()

    # Dedicated read leases may move between worker threads on successive checkouts.
    with PooledDB(sqlite3, mincached=1, maxcached=2, maxconnections=2, blocking=True,
                  database=path, check_same_thread=False) as pool:
        def read(sensor):
            with pool.dedicated_connection() as lease, lease.cursor() as cur:
                cur.execute('select value from reading where sensor=?', (sensor,))
                return cur.fetchone()[0]

        with ThreadPoolExecutor(4) as workers:
            print(list(workers.map(read, ['north', 'south', 'north', 'south'])))

    with PooledDB(sqlite3, maxconnections=1, database=path) as small:
        with small.connection():
            try:
                small.connection()
            except TooManyConnectionsError:
                print('The only connection is busy')

    store = PersistentDB(sqlite3, closeable=True, database=path)
    writer = store.connection()
    assert writer is store.connection()
    with writer, writer.cursor() as cur:
        cur.execute('update reading set value=? where sensor=?', (14, 'north'))
    writer.close()

    simple = SimplePooledDB(sqlite3, 1, database=path)
    with simple.getConnection() as lease:
        cur = lease.cursor()
        try:
            cur.execute('select sum(value) from reading')
            print(cur.fetchone()[0])
        finally:
            cur.close()
    simple.close()


if __name__ == '__main__':
    with TemporaryDirectory() as directory:
        main(directory)
