"""Run with python -m examples.pool_policies."""
import sqlite3

from dbutils import (DynamicPooledDB, HealthCheckPooledDB, PerformanceOptimizedPooledDB,
                     ResourceAllocationPooledDB)


def main():
    options = dict(mincached=1, maxcached=3, maxconnections=6,
                   database=':memory:', check_same_thread=False)
    with DynamicPooledDB(sqlite3, **options) as pool:
        pool.dynamic_expand()
        pool.dynamic_shrink()
        pool.dynamic_adjust_config(mincached=2, maxcached=4)
        pool.auto_cleanup()

    with HealthCheckPooledDB(sqlite3, health_check_interval=60, **options) as pool:
        pool.health_check()
        print(pool.health_report())

    with ResourceAllocationPooledDB(sqlite3, blocking=True, **options) as pool:
        pool.ensure_fairness()
        pool.set_priority('high')
        with pool.connection() as con, con.cursor() as cur:
            cur.execute('select 1')
        pool.dynamic_adjust_strategy()

    with PerformanceOptimizedPooledDB(sqlite3, blocking=True, **options) as pool:
        pool.set_performance_tuning_config(acquisition_timeout=2, release_timeout=1)
        for _ in range(20):
            with pool.connection() as con, con.cursor() as cur:
                cur.execute('select 1')
        print(pool.performance_report())


if __name__ == '__main__':
    main()
