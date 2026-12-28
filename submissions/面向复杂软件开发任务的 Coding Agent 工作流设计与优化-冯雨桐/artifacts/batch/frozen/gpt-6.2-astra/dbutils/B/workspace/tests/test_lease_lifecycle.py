"""Regression tests for transaction and cursor ownership across lease returns."""

import sqlite3
import unittest

from dbutils import InvalidConnectionError, PersistentDB, PooledDB, connect


class LeaseLifecycleTests(unittest.TestCase):
    def pool(self, **kwargs):
        pool = PooledDB(sqlite3, maxconnections=1, database=':memory:', **kwargs)
        self.addCleanup(pool.close)
        return pool

    def test_cursor_cannot_write_into_next_transaction(self):
        pool = self.pool()
        with pool.dedicated_connection() as first:
            cur = first.cursor()
            cur.execute('CREATE TABLE t (value INTEGER)')
            execute = cur.execute
            saved_fetch = cur.fetchone
            self.assertIs(cur.connection, first)
        with pool.dedicated_connection() as second:
            second.begin()
            with self.assertRaises(InvalidConnectionError):
                execute('INSERT INTO t VALUES (42)')
            with self.assertRaises(InvalidConnectionError):
                saved_fetch()
            second.commit()
            self.assertEqual(second.cursor().execute('SELECT * FROM t').fetchall(), [])

    def test_each_shared_lease_owns_its_cursors(self):
        class Driver:
            threadsafety = 2
            connect = staticmethod(sqlite3.connect)

        pool = PooledDB(Driver, maxshared=1, maxconnections=1, database=':memory:')
        self.addCleanup(pool.close)
        first = pool.connection()
        with pool.connection() as other:
            old_cursor = first.cursor()
            current = other.cursor().execute('SELECT 1')
            first.close()
            with self.assertRaises(InvalidConnectionError):
                old_cursor.execute('SELECT 2')
            self.assertEqual(next(current), (1,))

    def test_deferred_constraint_failure_forces_rollback_on_return(self):
        pool = self.pool(reset=False, setsession=['PRAGMA foreign_keys=ON'])
        with pool.connection() as first:
            cur = first.cursor()
            cur.execute('CREATE TABLE p (id INTEGER PRIMARY KEY)')
            cur.execute('CREATE TABLE c (id REFERENCES p DEFERRABLE INITIALLY DEFERRED)')
            first.begin()
            cur.execute('INSERT INTO c VALUES (1)')
            with self.assertRaises(sqlite3.IntegrityError):
                first.commit()
            self.assertTrue(first.in_transaction)
        with pool.connection() as second:
            self.assertFalse(second.in_transaction)
            self.assertEqual(second.cursor().execute('SELECT * FROM c').fetchall(), [])

    def test_failed_rollback_discards_physical_connection(self):
        class BadRollback(sqlite3.Connection):
            def rollback(self):
                raise sqlite3.OperationalError('rollback failed')

        pool = self.pool(reset=False, factory=BadRollback)
        with pool.connection() as first:
            first.begin()
            raw = first._con._con
        with pool.connection() as second:
            self.assertIsNot(second._con._con, raw)
            with self.assertRaises(sqlite3.ProgrammingError):
                raw.cursor()

    def test_positional_closeable_and_driver_arguments(self):
        db = connect(sqlite3, None, None, None, False, ':memory:', ping=2)
        self.addCleanup(db._close)
        db.cursor().execute('CREATE TABLE t (value INTEGER)')
        db.close()
        self.assertEqual(db.cursor().execute('SELECT * FROM t').fetchall(), [])
        self.assertEqual(db._ping, 2)
        persistent = PersistentDB(sqlite3, None, None, None, 4, True, None, ':memory:')
        handle = persistent.connection()
        self.assertEqual(handle._ping, 4)
        handle.close()
        self.assertTrue(handle._closed)
