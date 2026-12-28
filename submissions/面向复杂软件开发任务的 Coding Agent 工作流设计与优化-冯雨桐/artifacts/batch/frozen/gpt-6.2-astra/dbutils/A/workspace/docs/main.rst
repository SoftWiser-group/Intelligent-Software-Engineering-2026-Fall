Connection management with DBUtils
=================================

Choosing a manager
------------------

Use PooledDB for short-lived requests with predictable database concurrency. The pool owns the physical connections. Each request owns a lease until it calls close(). A steady connection wraps each driver handle and tracks successful executions since the last reconnect.

.. image:: dependencies_db.png
   :alt: PooledDB and PersistentDB both delegate connection management to SteadyDB.

Use PersistentDB when a worker needs its own long-lived session. The thread-local store returns the same wrapper on every checkout. Session commands run on physical connection creation, including recovery. The closeable option allows a worker to release its handle before its thread exits.

.. image:: persistent.png
   :alt: Separate workers retain separate persistent connections.

Borrowing and returning
-----------------------

The pool creates mincached physical connections at initialization. When the idle cache is empty it opens a connection up to maxconnections. A positive maxcached bounds the number retained after a burst. With blocking enabled a condition variable puts a waiting caller to sleep until capacity changes. Close the pool at application shutdown to release idle handles and wake waiting workers.

.. image:: pooled.png
   :alt: Workers borrow from one pool and return leases for reuse.

For an explicit transaction, use a dedicated lease. Call begin() to prevent rotation or automatic retries inside the transaction. The driver controls when the server-side transaction begins. Configure its transaction mode appropriately. A pooled context releases the lease. Commit the work before leaving it.

::

    with pool.dedicated_connection() as db:
        db.begin()
        try:
            with db.cursor() as cur:
                cur.execute('update inventory set quantity=quantity-1 where item=?', (item,))
            db.commit()
        except Exception:
            db.rollback()
            raise

Shared connections
------------------

Drivers with DB-API threadsafety of at least 2 can use shared leases. maxshared controls how many physical sessions may be shared. Once those slots fill, checkout selects the least-used shareable session. Active explicit transactions are excluded. Applications using session variables, implicit transactions or cursor results that must survive other clients' work should use dedicated leases. Driver thread restrictions still apply when a handle changes workers between checkouts.

Recovery and limits
-------------------

maxusage counts successful executions on each physical handle. Cursor creation and result fetching do not increment the counter. When a limit is reached outside an explicit transaction, the next cursor or execution creates a replacement and reapplies setsession. Reopen also occurs after an explicit close on a steady connection.

Outside explicit transactions, a configured failure permits one replay of the failing operation. Restrict failures to the connection-loss exceptions appropriate for your driver. Execute writes inside explicit transactions. If commit raises after communication is lost, use application data to determine whether the server committed the work.

The ping mask controls proactive driver pings at checkout (1), cursor creation (2) and execution (4). Combine the bits when the extra checks justify their round-trip cost. The wrapper uses driver validity indicators when available. Driver connect and statement timeouts are supplied as driver-specific keyword arguments.

PostgreSQL
----------

The Pg classes use classic PyGreSQL by default. query() returns the native query result. get_tables(), begin(), end(), commit(), rollback(), reset() and reopen() are available on steady Pg connections. For DB-API drivers, pass creator=pgdb and use cursors with the driver's parameter style. The example in examples/postgres.py accepts a database name and reads server credentials through the driver.

.. image:: dependencies_pg.png
   :alt: PooledPg and PersistentPg use SteadyPg for PostgreSQL access.

Policy pools
------------

DynamicPooledDB increases the idle budget under checkout pressure. dynamic_adjust_config() changes the warm cache target and upper idle limit together. dynamic_shrink() reduces the budget and closes excess handles. auto_cleanup() releases idle handles above the warm target.

HealthCheckPooledDB periodically checks idle handles. Set health_check_interval=0 for manual inspections. health_report() counts valid and invalid idle handles and reports the number checked out. health_check() replaces failed handles where possible. auto_cleanup_invalid() simply removes them. Use a driver that allows idle handles to be probed by the monitor thread.

ResourceAllocationPooledDB supports FIFO admission within priority levels in fair mode. set_priority() changes the calling thread's priority. Efficient mode reuses the most recently returned handle. dynamic_adjust_strategy() uses fair admission under contention and efficient reuse otherwise.

PerformanceOptimizedPooledDB warms the cache, reuses recent connections and limits unnecessary wakeups in dedicated pools. performance_report() returns mean checkout and physical-return times in seconds. With blocking enabled, acquisition_timeout bounds waiting for capacity. release_timeout causes a slow-to-reset handle to be discarded after reset completes. Set driver timeouts separately to bound network operations.

Lightweight pools
-----------------

SimplePooledDB and SimplePooledPg preserve driver connection state between leases. Finish transactions and close all cursors before returning a lease. These pools block at their connection limit. getConnection() is an alias for connection().
