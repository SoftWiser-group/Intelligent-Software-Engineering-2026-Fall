DBUtils usage guide
==================

Driver configuration
--------------------

The DB-API managers accept a driver module or a callable that creates a
connection. Extra connection arguments go to the driver. ``PooledDB`` uses
``threadsafety`` from the factory, driver, or resulting connection. Sharing
requires a level of at least 2. Choose dedicated leases for transactions and
close all cursors before returning a lease.
Configure any additional thread-affinity constraints imposed by your driver
before reusing connections across threads.

Pooling
-------

``mincached`` opens idle connections at startup. ``maxcached`` limits how
many the pool retains on return, and ``maxconnections`` bounds the number of
physical connections. A zero value for either maximum allows unlimited
capacity. ``maxshared`` bounds the number of physical connections available
for sharing. Sharing is disabled when it is zero. ``blocking=False`` raises
``TooManyConnectionsError`` at capacity. ``reset=True`` rolls back connections
before reuse. ``reset=False`` rolls back transactions marked with ``begin()``.
``close()`` drains idle connections and discards older leases on their return.

``SimplePooledDB`` uses its limit for idle connections. It offers
``getConnection()`` as an alias of ``connection()``. Close its cursors and
finalize its transactions yourself. The next borrower sees the driver state
you leave behind.

Session setup and recovery
--------------------------

Pass an iterable of SQL commands as ``setsession``. DBUtils runs these
commands on each new physical connection. ``maxusage`` counts successful
executions and recycles the physical connection at the next eligible use.
``failures`` accepts an exception class or iterable of classes. For drivers
with a ``ping()`` method, use the sum of bit flags 1 for checkout, 2 for
cursor creation, and 4 for execution. Use 0 to disable those checks.

Call ``begin()`` for work that must stay on one physical connection. Errors
in an explicit transaction propagate to the caller. Use a steady connection
context to commit on success and roll back on exception. When retrying writes
at the application level, account for an ambiguous commit outcome.

PostgreSQL
----------

Install the ``postgresql`` extra to use PyGreSQL. Classic connections provide
``query()``, ``get_tables()``, and ``begin()``, ``commit()``, and ``end()``.
``SteadyPgConnection.reopen()`` starts a physical session and reapplies
``setsession``. The same session settings are used following a reconnect.

.. code-block:: python

   from dbutils import PooledPg, SteadyPgConnection

   classic = SteadyPgConnection(dbname='example')
   try:
       print(classic.get_tables())
   finally:
       classic.close()

   pool = PooledPg(dbapi=True, database='example', maxconnections=4)
   with pool.dedicated_connection() as connection:
       with connection.cursor() as cursor:
           cursor.execute('SELECT 1')
           print(cursor.fetchone())
   pool.close()

Pool extensions
---------------

Dynamic configuration can lower idle or total limits while leases are
checked out. Existing leases continue to work. Returning them brings the
pool back within its new limit. ``auto_cleanup()`` trims idle connections
above ``mincached``.

Health reports count idle connections. Probes use driver ping or state when
available, with cursor creation and closure as a fallback. Manual reports
leave the cache intact. Call ``auto_cleanup_invalid()`` to remove failed
connections. Periodic cleanup runs on checkout when the health interval has
elapsed. ``health_check_interval=None`` selects manual checks only.

Fair allocation gives higher priority requests precedence and preserves
arrival order within each priority. Use ``connection(priority='high')`` to
set priority for a single request. Efficient allocation prefers recently
returned connections and eligible shared connections. Adaptive allocation
uses ordered waiting and enables efficient reuse when requests compete.

Performance reports give average acquisition and release durations in
seconds. ``acquisition_timeout`` limits how long a blocking request waits
for capacity and raises ``AcquisitionTimeoutError`` when that time elapses.
Driver connection setup controls its own timeout. ``release_timeout`` sets
a threshold for recording slow releases. Rollback is synchronous, and the
connection stays reserved until it finishes.
