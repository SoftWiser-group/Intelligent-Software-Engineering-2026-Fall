DBUtils user guide
==================

Install the package with ``python -m pip install .``. Install the
``postgresql`` extra to use the classic PyGreSQL interface. DB-API connections
use the driver supplied by the application.

.. image:: dependencies_db.png
   :alt: PooledDB and PersistentDB use SteadyDB, which calls a DB-API driver

.. image:: dependencies_pg.png
   :alt: PooledPg and PersistentPg use SteadyPg, which calls PyGreSQL

Connection lifetimes
--------------------

``PooledDB`` lends out context-managed connections. The pool opens ``mincached``
connections at startup, keeps up to ``maxcached`` idle, and enforces the total
limit ``maxconnections``. A blocking pool accepts an optional ``timeout`` on
``connection()``. Catch ``TooManyConnectionsError`` when a checkout times out
or when a nonblocking pool is at capacity. Driver timeout options belong in the
pool constructor and apply to the database call itself.

.. image:: pooled.png
   :alt: Multiple workers borrow connections from a single pool

Enable ``maxshared`` only for drivers that share connection objects safely.
Borrow a dedicated connection for transactions. After explicitly committing
successful writes, exit the lease context or call ``close()``. The pool normally
rolls back pending work before caching the physical connection.

``PersistentDB`` gives each thread its own connection. Call ``close()`` on
the manager from the owning thread to release it. ``steady_connection()`` opens
an independent connection. A simple pool instead holds a bounded idle cache and
opens extra connections on demand. Callers finish transactions and close
cursors before returning a connection to a simple pool.

.. image:: persistent.png
   :alt: Each worker thread retains a different persistent connection

Recovery and transactions
-------------------------

Steady connections replay ``setsession`` commands on physical connection
creation. ``maxusage`` counts successful executions. Use ``failures`` to select
driver exceptions that trigger a reconnect. ``ping`` is a bit mask with bits
1, 2 and 4 for checkout, cursor creation and execution respectively. The driver
must expose a ping method for active ping checks.

Use ``begin()`` or enter a steady connection context to protect transactions
from automatic retries. On failure, the steady connection context rolls back.
On success, it commits. The caller can retry the whole transaction when doing
so is safe.

Pool tuning
-----------

Dynamic pools grow their idle cache under load and expose explicit resizing and
cleanup methods. Health checks probe idle connections and remove failed
connections. Resource allocation pools support priority scheduling and FIFO
ordering within a priority level. Performance pools record checkout and return
timings and can move dedicated connection preparation and reset work outside
the pool lock.

Run ``python -m examples.pooled_sqlite`` for a basic transaction,
``python -m examples.persistent_and_simple`` for thread-local and simple
connections, or ``python -m examples.pool_tuning`` for concurrent checkouts.
The example ``python -m examples.postgresql`` works with an accessible
PostgreSQL database and PyGreSQL installed.
