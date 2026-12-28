"""Performance optimization example for DBUtils.

Run with: python examples/performance_optimization.py

Compares direct connections with pooled connections and shows the
performance monitoring features of PerformanceOptimizedPooledDB.
"""

import sqlite3
from time import perf_counter

from dbutils.performance_optimized_pooled_db import PerformanceOptimizedPooledDB
from dbutils.pooled_db import PooledDB

N = 2000


def direct_connections():
    start = perf_counter()
    for _i in range(N):
        db = sqlite3.connect(':memory:')
        cursor = db.cursor()
        cursor.execute('select 1')
        cursor.fetchone()
        cursor.close()
        db.close()
    return perf_counter() - start


def pooled_connections():
    pool = PooledDB(
        sqlite3, mincached=1, maxcached=2, maxconnections=2,
        blocking=True, database=':memory:', check_same_thread=False)
    start = perf_counter()
    for _i in range(N):
        db = pool.connection()
        cursor = db.cursor()
        cursor.execute('select 1')
        cursor.fetchone()
        cursor.close()
        db.close()
    elapsed = perf_counter() - start
    pool.close()
    return elapsed


def monitored_pool():
    pool = PerformanceOptimizedPooledDB(
        sqlite3, mincached=2, maxcached=5, performance_optimization=True,
        database=':memory:', check_same_thread=False)
    pool.optimize_connection_acquisition()
    pool.optimize_cache_strategy()
    pool.optimize_concurrency()
    pool.set_performance_tuning_config(acquisition_timeout=10, release_timeout=5)
    for _i in range(N):
        db = pool.connection()
        db.cursor().execute('select 1')
        db.close()
    report = pool.performance_report()
    print('acquisitions: %d, releases: %d' % (
        report['total_acquisitions'], report['total_releases']))
    print('average acquisition time: %.9f s' % (
        report['connection_acquisition_time'],))
    print('average release time:     %.9f s' % (
        report['connection_release_time'],))
    pool.close()


if __name__ == '__main__':
    direct = direct_connections()
    pooled = pooled_connections()
    print(f'{N} direct connections: {direct:.4f} s')
    print(f'{N} pooled connections: {pooled:.4f} s')
    print(f'speedup: {direct / pooled:.2f}x')
    monitored_pool()
    print('Performance example finished successfully.')
