"""Run concurrent checkouts and report mean acquisition and release times."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

from dbutils import PerformanceOptimizedPooledDB


def main():
    pool = PerformanceOptimizedPooledDB(
        sqlite3, mincached=2, maxcached=4, maxconnections=8, blocking=True,
        maxusage=1000, performance_optimization=True, database=':memory:',
        check_same_thread=False,
    )
    pool.set_performance_tuning_config(acquisition_timeout=2, release_timeout=1)

    def calculate(number):
        with pool.dedicated_connection() as db, db.cursor() as cursor:
            cursor.execute('SELECT ? * ?', (number, number))
            return cursor.fetchone()[0]

    try:
        with ThreadPoolExecutor(max_workers=8) as workers:
            squares = list(workers.map(calculate, range(200)))
        print('Sum of squares:', sum(squares))
        for metric, value in pool.performance_report().items():
            print(f'{metric}: {value}')
    finally:
        pool.close()


if __name__ == '__main__':
    main()
