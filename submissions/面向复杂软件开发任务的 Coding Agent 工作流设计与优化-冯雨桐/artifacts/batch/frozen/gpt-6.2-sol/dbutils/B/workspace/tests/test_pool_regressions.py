"""Focused regressions for pool extensions and cursor lifetime."""

import sqlite3
import unittest
from queue import Queue
from threading import Event, Thread
from time import monotonic, sleep

import dbutils
from dbutils import (
    AcquisitionTimeoutError,
    DynamicPooledDB,
    HealthCheckPooledDB,
    PerformanceOptimizedPooledDB,
    ResourceAllocationPooledDB,
    TooManyConnectionsError,
)


class PoolRegressions(unittest.TestCase):
    def test_core_exports_and_chained_cursor(self):
        self.assertTrue(dbutils.__version__)
        with self.assertRaises(dbutils.NotSupportedError):
            dbutils.PooledDB(type('UnsafeDriver', (), {'threadsafety': 0}))
        con = dbutils.SteadyPgConnection(dbapi=sqlite3, database=':memory:')
        self.addCleanup(con.close)
        self.assertEqual(con.cursor().execute('SELECT 42').fetchone(), (42,))
        self.assertEqual(list(con.cursor().execute('SELECT 3')), [(3,)])

    def test_live_resize_preserves_active_leases(self):
        pool = DynamicPooledDB(sqlite3, maxcached=3, maxconnections=6, database=':memory:')
        self.addCleanup(pool.close)
        with pool.connection() as first, pool.connection() as second:
            self.assertGreater(pool.dynamic_expand(), 3)
            self.assertLess(pool.dynamic_shrink(), 3)
            pool.dynamic_adjust_config(mincached=1, maxcached=1, maxconnections=1)
            with self.assertRaises(TooManyConnectionsError):
                pool.connection()
            for lease in (first, second):
                with lease.cursor() as cursor:
                    self.assertEqual(cursor.execute('SELECT 1').fetchone(), (1,))
        self.assertEqual(len(pool._idle_cache), 1)
        pool.dynamic_adjust_config(mincached=0)
        self.assertEqual(pool.auto_cleanup(), 1)

    def test_health_reports_and_discards_closed_idle_connection(self):
        pool = HealthCheckPooledDB(sqlite3, mincached=2, database=':memory:')
        self.addCleanup(pool.close)
        broken = pool._idle_cache[0]
        broken._con.close()
        self.assertEqual(pool.health_check(), {'valid_connections': 1, 'invalid_connections': 1})
        self.assertEqual(pool.auto_cleanup_invalid(), 1)
        self.assertNotIn(broken, pool._idle_cache)
        self.assertEqual(pool.health_report()['invalid_connections'], 0)
        with pool.connection() as lease, lease.cursor() as cursor:
            self.assertEqual(cursor.execute('SELECT 2').fetchone(), (2,))

    def test_periodic_probe_runs_on_checkout(self):
        pool = HealthCheckPooledDB(sqlite3, mincached=1, health_check_interval=0,
                                   database=':memory:')
        self.addCleanup(pool.close)
        broken = pool._idle_cache[0]
        broken._con.close()
        with pool.connection() as lease, lease.cursor() as cursor:
            self.assertIsNot(lease._con, broken)
            self.assertEqual(cursor.execute('SELECT 2').fetchone(), (2,))

    def test_callable_factory_safety_is_checked_before_first_lease(self):
        class Connection:
            def __init__(self, safety):
                self.threadsafety = safety
                self.closed = False

            def rollback(self):
                pass

            def close(self):
                self.closed = True

        created = []

        def unsafe_factory():
            con = Connection(0)
            created.append(con)
            return con

        pool = dbutils.PooledDB(unsafe_factory)
        self.addCleanup(pool.close)
        with self.assertRaises(dbutils.NotSupportedError):
            pool.connection()
        self.assertTrue(created[0].closed)
        self.assertEqual(pool._connections, 0)

        pool = dbutils.PooledDB(lambda: Connection(2), maxshared=1, maxconnections=1)
        self.addCleanup(pool.close)
        with pool.connection() as first, pool.connection() as second:
            self.assertIs(first._con, second._con)
            self.assertEqual(pool._connections, 1)

    def test_idle_retention_adjusts_to_demand(self):
        pool = DynamicPooledDB(sqlite3, maxcached=3, maxconnections=3, database=':memory:')
        self.addCleanup(pool.close)
        with pool.connection(), pool.connection(), pool.connection() as lease:
            self.assertEqual(pool._idle_target, 3)
            with self.assertRaises(TooManyConnectionsError):
                pool.connection()
            self.assertEqual(lease.cursor().execute('SELECT 1').fetchone(), (1,))
        self.assertEqual(len(pool._idle_cache), 3)
        for _ in range(4):
            with pool.connection():
                pass
        self.assertEqual(len(pool._idle_cache), 1)
        self.assertEqual(pool._maxcached, 3)

    def test_periodic_health_worker_probes_idle_and_stops_on_close(self):
        probed, discarded = Event(), Event()

        class Connection:
            threadsafety = 2

            def ping(self, reconnect):
                probed.set()
                return False

            def close(self):
                discarded.set()

        pool = HealthCheckPooledDB(Connection, mincached=1, health_check_interval=0.02)
        self.addCleanup(pool.close)
        worker = pool._health_worker
        self.assertTrue(probed.wait(2))
        self.assertTrue(discarded.wait(2))
        self.assertEqual(pool.health_report(), {'valid_connections': 0, 'invalid_connections': 0})
        pool.close()
        self.assertFalse(worker.is_alive())

    def test_priorities_preserve_order_within_a_priority(self):
        pool = ResourceAllocationPooledDB(sqlite3, maxconnections=1, blocking=True,
                                          database=':memory:', check_same_thread=False)
        self.addCleanup(pool.close)
        order = Queue()
        workers = []

        def acquire(label, priority):
            with pool.connection(priority=priority):
                order.put(label)

        with pool.connection():
            for index, (label, priority) in enumerate(
                [('first', 'normal'), ('second', 'normal'), ('urgent', 'high')], start=1
            ):
                worker = Thread(target=acquire, args=(label, priority), daemon=True)
                workers.append(worker)
                worker.start()
                deadline = monotonic() + 2
                while monotonic() < deadline:
                    with pool._lock:
                        if len(pool._waiters) == index:
                            break
                    sleep(0.001)
                else:
                    self.fail('Request did not join the wait queue')
        self.assertEqual([order.get(timeout=2) for _ in workers], ['urgent', 'first', 'second'])
        for worker in workers:
            worker.join(2)
            self.assertFalse(worker.is_alive())
        pool.set_allocation_strategy('efficient')
        pool.ensure_fairness()
        pool.dynamic_adjust_strategy()
        self.assertTrue(pool._fairness_enabled and pool._efficiency_enabled)
        self.assertTrue(pool._dynamic_strategy_enabled)
        self.assertEqual(len(pool._idle_cache), 1)

    def test_wait_timeout_and_release_metrics(self):
        pool = PerformanceOptimizedPooledDB(sqlite3, maxconnections=1, blocking=True,
                                            database=':memory:')
        self.addCleanup(pool.close)
        pool.optimize_connection_acquisition()
        pool.optimize_cache_strategy()
        pool.optimize_concurrency()
        pool.set_performance_tuning_config(acquisition_timeout=0.02, release_timeout=0)
        with pool.dedicated_connection():
            with self.assertRaises(AcquisitionTimeoutError):
                pool.dedicated_connection()
        with pool.connection():
            pass
        report = pool.performance_report()
        self.assertEqual(report['acquisition_timeouts'], 1)
        self.assertEqual(report['release_count'], 2)
        self.assertGreater(report['connection_acquisition_time'], 0)
        self.assertGreater(report['connection_release_time'], 0)
        self.assertTrue(report['acquisition_optimized'])
        self.assertTrue(report['cache_strategy_optimized'])
        self.assertTrue(report['concurrency_optimized'])
