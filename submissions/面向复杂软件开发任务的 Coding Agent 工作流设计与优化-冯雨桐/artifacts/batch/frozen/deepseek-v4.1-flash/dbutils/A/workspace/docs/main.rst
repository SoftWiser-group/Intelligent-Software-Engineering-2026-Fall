DBUtils Documentation
=====================

DBUtils provides stable, persistent, and pooled database connections for
multi-threaded Python applications.  The package works with DB-API 2
compatible drivers and includes dedicated helpers for the classic PyGreSQL
interface.

Installation
------------

Install the package from the project directory::

    pip install .

For PostgreSQL support and development tools::

    pip install ".[pg,docs,test]"

Pooled connections
------------------

``PooledDB`` manages a cache of idle connections.  Connections are wrapped
in ``SteadyDBConnection`` objects, so a lost connection is reopened
automatically.  The same pool can safely be shared by all application
threads.

.. code-block:: python

    import pgdb
    from dbutils.pooled_db import PooledDB

    pool = PooledDB(
        creator=pgdb,
        mincached=5,
        maxcached=20,
        maxshared=10,
        maxconnections=50,
        blocking=True,
        maxusage=1000,
        setsession=["set datestyle to german"],
        ping=1,
        database="mydb",
        user="user",
        password="secret",
    )

    db = pool.connection()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users")
        rows = cursor.fetchall()
        cursor.close()
    finally:
        db.close()

Use ``pool.connection(shareable=False)`` or
``pool.dedicated_connection()`` to request a connection that is not shared
with other callers.

Pool parameters
~~~~~~~~~~~~~~~

``creator``
    A DB-API 2 module or a callable returning a new connection.

``mincached``
    Number of idle connections created when the pool is initialized.

``maxcached``
    Maximum number of idle connections.  Zero means no limit.

``maxshared``
    Maximum number of shared connections.  Zero means every connection is
    dedicated.

``maxconnections``
    Hard upper limit for the total number of connections.  Zero means no
    limit.

``blocking``
    If true, wait for a free connection when the limit is reached.  If
    false, raise ``TooManyConnectionsError``.

``maxusage``
    Maximum number of uses of one connection before it is reopened.  Zero
    means unlimited.

``setsession``
    SQL commands executed when a connection is created or reopened.

``reset``
    Roll back the current transaction when a connection is returned.

``failures``
    Exception class or tuple of classes identifying a failed connection.

``ping``
    Bit mask controlling connection checks: 1 on request, 2 when creating a
    cursor, 4 when executing a query, and 7 for all checks.

Persistent connections
----------------------

``PersistentDB`` stores one connection in a ``threading.local`` object.
Every thread automatically receives its own connection, and repeated calls
in the same thread return the same object.

.. code-block:: python

    import pgdb
    from dbutils.persistent_db import PersistentDB

    persist = PersistentDB(
        creator=pgdb,
        maxusage=5000,
        setsession=["set timezone to UTC"],
        ping=2,
        closeable=False,
        database="mydb",
    )

    db = persist.connection()
    db.begin()
    try:
        cursor = db.cursor()
        cursor.execute("INSERT INTO users VALUES (?, ?)", ("John", "Doe"))
        db.commit()
    except Exception:
        db.rollback()
        raise

Hardened connections
--------------------

``steady_db.connect()`` wraps a single connection.  It limits the number of
uses, reapplies session commands after a reconnect, retries operations that
fail because the connection was lost, and supports the context manager
protocol.

.. code-block:: python

    import pgdb
    from dbutils.steady_db import connect

    db = connect(
        pgdb,
        maxusage=10000,
        setsession=["set datestyle to german"],
        database="mydb",
    )

    with db:
        db.cursor().execute("UPDATE counters SET value = value + 1")

    db.close()

Simple pool
-----------

``simple_pooled_db.PooledDB`` is a lightweight transparent pool.  Calling
``close()`` on the returned proxy immediately returns the raw connection to
the cache.

.. code-block:: python

    import pgdb
    from dbutils.simple_pooled_db import PooledDB

    pool = PooledDB(pgdb, 5, database="mydb", user="user")
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users")
    cursor.close()
    db.close()

PostgreSQL helpers
------------------

The ``persistent_pg``, ``pooled_pg``, ``steady_pg``, and
``simple_pooled_pg`` modules use the classic PyGreSQL API.

.. code-block:: python

    from dbutils.steady_pg import SteadyPgConnection

    db = SteadyPgConnection(maxusage=100, dbname="mydb")
    result = db.query("select version()")
    db.begin()
    db.query("update counters set value = value + 1")
    db.commit()
    db.close()

Exception handling
------------------

``PooledDBError`` is the base class for pool errors.  Its subclasses are
``NotSupportedError``, ``TooManyConnectionsError``, and
``InvalidConnectionError``.  Persistent and steady modules define
``PersistentDBError`` and ``SteadyDBError`` respectively.

.. code-block:: python

    from dbutils.pooled_db import (
        NotSupportedError,
        PooledDB,
        TooManyConnectionsError,
    )

    try:
        db = pool.connection()
    except TooManyConnectionsError:
        db = None
    except NotSupportedError:
        raise

Health, scaling, and performance
--------------------------------

Additional pool variants are provided for operational use:

``DynamicPooledDB``
    Runtime cache expansion, shrinking, cleanup, and reconfiguration.

``HealthCheckPooledDB``
    Idle-connection health checks and reports.

``ResourceAllocationPooledDB``
    Fairness, priority, and allocation strategy controls.

``PerformanceOptimizedPooledDB``
    Acquisition/release timing reports and tuning switches.

All of these classes inherit from ``PooledDB`` and accept the same
connection parameters.

Thread safety
-------------

``PooledDB`` and the simple pool serialize access to their internal caches.
``PersistentDB`` uses thread-local storage, so a connection is never handed
to another thread by accident.  The underlying DB-API driver must still be
used according to its declared ``threadsafety`` level.  Modules with a
threadsafety level of zero are rejected by ``PooledDB``.

License
-------

MIT.  See the ``LICENSE`` file.
