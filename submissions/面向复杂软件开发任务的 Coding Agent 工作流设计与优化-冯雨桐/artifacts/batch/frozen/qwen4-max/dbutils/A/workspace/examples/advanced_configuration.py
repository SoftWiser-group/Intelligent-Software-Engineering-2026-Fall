"""Advanced configuration examples for DBUtils.

Run with: python examples/advanced_configuration.py
"""

import sqlite3
from threading import Thread

from dbutils.dynamic_pooled_db import DynamicPooledDB
from dbutils.health_check_pooled_db import HealthCheckPooledDB
from dbutils.performance_optimized_pooled_db import PerformanceOptimizedPooledDB
from dbutils.persistent_db import PersistentDB
from dbutils.pooled_db import PooledDB
from dbutils.resource_allocation_pooled_db import ResourceAllocationPooledDB


def production_pool():
    """Recommended configuration for production environments."""
    pool = PooledDB(
        creator=sqlite3,
        mincached=5,           # keep 5 connections warm
        maxcached=20,          # up to 20 idle connections
        maxshared=10,          # up to 10 shared connections
        maxconnections=50,     # up to 50 total connections
        blocking=True,         # block and wait when the limit is reached
        maxusage=1000,         # recycle connections after 1000 uses
        setsession=[],         # e.g. ['set datestyle to german']
        ping=1,                # check the connection when requested
        database=':memory:', check_same_thread=False)
    db = pool.connection()
    db.cursor().execute('select 1')
    db.close()
    pool.close()


def high_concurrency_persistent():
    """Recommended configuration for high-concurrency web apps."""
    persist = PersistentDB(
        creator=sqlite3,
        maxusage=5000,
        setsession=[],         # e.g. ['set timezone to UTC']
        ping=2,
        closeable=False,
        database=':memory:', check_same_thread=False)

    def worker():
        db = persist.connection()
        cursor = db.cursor()
        cursor.execute('select 1')
        cursor.fetchall()
        cursor.close()

    threads = [Thread(target=worker) for _i in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


def advanced_pools():
    """Dynamic scaling, health checks, allocation and performance."""
    dynamic = DynamicPooledDB(
        sqlite3, mincached=2, maxcached=10, maxconnections=20,
        database=':memory:', check_same_thread=False)
    dynamic.dynamic_expand()
    print('expanded maxcached:', dynamic._maxcached)
    dynamic.dynamic_shrink()
    print('shrunk maxcached:', dynamic._maxcached)
    dynamic.auto_cleanup()
    dynamic.dynamic_adjust_config(mincached=3, maxcached=15)

    health = HealthCheckPooledDB(
        sqlite3, 2, health_check_interval=60,
        database=':memory:', check_same_thread=False)
    health.health_check()
    health.auto_cleanup_invalid()
    print('health report:', health.health_report()['valid_connections'],
          'valid connections')

    fair = ResourceAllocationPooledDB(
        sqlite3, 2, allocation_strategy='fair',
        database=':memory:', check_same_thread=False)
    fair.set_allocation_strategy('efficient')
    fair.set_priority('high')
    fair.ensure_fairness()
    fair.optimize_efficiency()
    fair.dynamic_adjust_strategy()

    fast = PerformanceOptimizedPooledDB(
        sqlite3, 2, performance_optimization=True,
        database=':memory:', check_same_thread=False)
    db = fast.connection()
    db.close()
    fast.optimize_connection_acquisition()
    fast.optimize_cache_strategy()
    fast.optimize_concurrency()
    fast.set_performance_tuning_config(acquisition_timeout=10, release_timeout=5)
    report = fast.performance_report()
    print('acquisition time: %.6f s' % report['connection_acquisition_time'])


if __name__ == '__main__':
    production_pool()
    high_concurrency_persistent()
    advanced_pools()
    print('All advanced examples finished successfully.')
