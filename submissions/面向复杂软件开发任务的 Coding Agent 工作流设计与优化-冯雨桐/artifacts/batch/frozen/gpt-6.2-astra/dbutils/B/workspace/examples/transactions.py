"""Run a transaction, roll back a failed insert, and inspect pool timings."""

import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

from dbutils import PerformanceOptimizedPooledDB


def main():
    with TemporaryDirectory() as directory:
        pool = PerformanceOptimizedPooledDB(
            sqlite3, database=str(Path(directory) / 'ledger.db'),
            check_same_thread=False, mincached=1, maxcached=2,
            maxconnections=4, maxusage=1000, blocking=True,
            setsession=['PRAGMA foreign_keys=ON'])
        pool.set_performance_tuning_config(acquisition_timeout=2, release_timeout=0.5)
        try:
            with pool.dedicated_connection() as db:
                with db.cursor() as cur:
                    cur.execute('CREATE TABLE ledger (id INTEGER PRIMARY KEY)')
                    for key in (1, 1, 2):
                        db.begin()
                        try:
                            cur.execute('INSERT INTO ledger VALUES (?)', (key,))
                            db.commit()
                        except sqlite3.IntegrityError:
                            db.rollback()
                    cur.execute('SELECT id FROM ledger ORDER BY id')
                    print(cur.fetchall())
            print(pool.performance_report())
        finally:
            pool.close()


if __name__ == '__main__':
    main()
