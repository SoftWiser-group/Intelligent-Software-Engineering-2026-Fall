"""Resize, probe, prioritize, and measure connection pools with SQLite."""

import sqlite3
from contextlib import closing

from dbutils import (
    AcquisitionTimeoutError,
    DynamicPooledDB,
    HealthCheckPooledDB,
    PerformanceOptimizedPooledDB,
    ResourceAllocationPooledDB,
)


def main():
    with closing(DynamicPooledDB(sqlite3, mincached=1, maxcached=2,
                                maxconnections=4, database=':memory:')) as pool:
        pool.dynamic_expand()
        pool.dynamic_adjust_config(mincached=2, maxcached=3)
        pool.dynamic_shrink()
        pool.auto_cleanup()

    with closing(HealthCheckPooledDB(sqlite3, mincached=2, database=':memory:',
                                     check_same_thread=False)) as pool:
        print('Idle health:', pool.health_report())
        pool.auto_cleanup_invalid()

    with closing(ResourceAllocationPooledDB(sqlite3, database=':memory:')) as pool:
        pool.ensure_fairness()
        pool.dynamic_adjust_strategy()
        with pool.connection(shareable=False, priority='high') as con, con.cursor() as cursor:
            assert cursor.execute('SELECT 1').fetchone() == (1,)

    with closing(PerformanceOptimizedPooledDB(
        sqlite3, maxconnections=1, blocking=True, database=':memory:',
        performance_optimization=True, acquisition_timeout=0.01,
    )) as pool:
        with pool.dedicated_connection():
            try:
                with pool.dedicated_connection():
                    raise AssertionError('The pool exceeded its connection limit')
            except AcquisitionTimeoutError:
                print('Checkout timed out at the configured limit')
        print('Pool timings:', pool.performance_report())


if __name__ == '__main__':
    main()
