"""Regression checks for cache policies, admission and lease lifetimes."""

import sqlite3
import unittest
from threading import Thread
from time import monotonic, sleep

from dbutils import (DynamicPooledDB, HealthCheckPooledDB, PerformanceOptimizedPooledDB,
                     ResourceAllocationPooledDB, TooManyConnectionsError, connect)


class PoolTests(unittest.TestCase):
    def pool(self, cls, **kwargs):
        pool = cls(sqlite3, database=':memory:', check_same_thread=False, **kwargs)
        self.addCleanup(pool.close)
        return pool

    def wait_for(self, predicate):
        deadline = monotonic() + 3
        while not predicate():
            if monotonic() > deadline:
                self.fail('Timed out waiting for pool state')
            sleep(0.005)

    def test_dynamic_shrink(self):
        pool = self.pool(DynamicPooledDB, mincached=3, maxcached=4, maxconnections=4)
        lease = pool.connection()
        pool.dynamic_expand()
        self.assertGreater(pool._maxcached, 4)
        pool.dynamic_shrink()
        pool.dynamic_adjust_config(mincached=0, maxcached=1)
        self.assertEqual(len(pool._idle_cache), 1)
        self.assertEqual(lease.cursor().execute('SELECT 1').fetchone(), (1,))
        lease.close()
        self.assertEqual(len(pool._idle_cache), 1)
        pool.auto_cleanup()
        self.assertEqual(len(pool._idle_cache), 0)

    def test_idle_health_cleanup(self):
        pool = self.pool(HealthCheckPooledDB, mincached=1, health_check_interval=0)
        pool._idle_cache[0]._con.close()
        self.assertEqual(pool.health_report()['invalid_connections'], 1)
        self.assertEqual(pool.auto_cleanup_invalid(), 1)
        with pool.connection() as con:
            self.assertEqual(con.cursor().execute('SELECT 2').fetchone(), (2,))
        self.assertEqual(pool.health_report(), {'valid_connections': 1, 'invalid_connections': 0})

    def test_periodic_idle_scan(self):
        pool = self.pool(HealthCheckPooledDB, mincached=1, health_check_interval=0.02)
        with pool._lock:
            pool._idle_cache[0]._con.close()
        self.wait_for(lambda: not pool._idle_cache)
        pool.close()
        self.assertFalse(pool._monitor_thread.is_alive())

    def test_ordered_allocation(self):
        pool = self.pool(ResourceAllocationPooledDB, maxconnections=1, blocking=True)
        first = pool.connection()
        order = []

        def borrow(index):
            with pool.connection():
                order.append(index)

        threads = []
        for index, priority in enumerate(('low', 'high', 'high')):
            pool.set_priority(priority)
            thread = Thread(target=borrow, args=(index,), daemon=True)
            thread.start()
            threads.append(thread)
            self.wait_for(lambda: len(pool._waiters) == index + 1)
        first.close()
        for thread in threads:
            thread.join(3)
        self.assertEqual(order, [1, 2, 0])

    def test_resource_capacity(self):
        pool = self.pool(ResourceAllocationPooledDB, maxconnections=1)
        with pool.connection():
            pool.set_allocation_strategy('efficient')
            pool.ensure_fairness()
            pool.optimize_efficiency()
            pool.dynamic_adjust_strategy()
            with self.assertRaises(TooManyConnectionsError):
                pool.connection()

    def test_tuned_checkout_and_return(self):
        pool = self.pool(PerformanceOptimizedPooledDB, blocking=True, maxconnections=1)
        first = pool.connection()
        pool.set_performance_tuning_config(acquisition_timeout=0.01, release_timeout=0)
        with self.assertRaises(TooManyConnectionsError):
            pool.connection()
        pool.set_performance_tuning_config(acquisition_timeout=2, release_timeout=1)
        thread = Thread(target=lambda: (sleep(0.05), first.close()), daemon=True)
        thread.start()
        with pool.connection():
            pass
        thread.join()
        first.close()
        report = pool.performance_report()
        self.assertGreaterEqual(report['connection_acquisition_time'], 0.04)
        self.assertGreater(report['connection_release_time'], 0)
        self.assertEqual((report['acquisitions'], report['releases']), (2, 2))

    def test_steady_reconnect_outside_transaction(self):
        db = connect(sqlite3, maxusage=1, setsession=['PRAGMA foreign_keys=ON'], database=':memory:')
        self.addCleanup(db.close)
        with db, db.cursor() as cur:
            cur.execute('CREATE TABLE t (id INT)')
            cur.execute('INSERT INTO t VALUES (1)')
            self.assertEqual(cur.execute('SELECT id FROM t').fetchone(), (1,))
        original = db._con
        with db.cursor() as cur:
            self.assertEqual(cur.execute('PRAGMA foreign_keys').fetchone(), (1,))
        self.assertIsNot(original, db._con)
        self.assertEqual(db._usage, 1)
