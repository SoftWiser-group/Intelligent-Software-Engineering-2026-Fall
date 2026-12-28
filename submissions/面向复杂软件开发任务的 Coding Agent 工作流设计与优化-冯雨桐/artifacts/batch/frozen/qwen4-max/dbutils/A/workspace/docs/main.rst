DBUtils User's Guide
====================

:Version: 3.1.0
:License: MIT

.. contents:: Table of Contents

Summary
-------

DBUtils is a suite of Python modules providing **stable, persistent and
pooled database connections for multi-threaded environments**.  It works
with any DB-API 2 compliant database module and provides dedicated
support for PostgreSQL via PyGreSQL.

The modules
-----------

DBUtils provides the following modules for generic DB-API 2 database
modules:

* ``steady_db``: hardened connections with automatic reconnection
  (``SteadyDBConnection``, ``SteadyDBCursor``, ``connect``)
* ``persistent_db``: thread-affine persistent connections
  (``PersistentDB``, ``local``)
* ``pooled_db``: a full-featured connection pool
  (``PooledDB``, ``SharedDBConnection``)
* ``simple_pooled_db``: a lightweight connection pool (``PooledDB``)

And these modules for PostgreSQL (PyGreSQL):

* ``steady_pg``: ``SteadyPgConnection`` for the classic ``pg`` API
* ``persistent_pg``: ``PersistentPg``
* ``pooled_pg``: ``PooledPg``
* ``simple_pooled_pg``: ``PooledPg``

Advanced pools built on top of ``PooledDB``:

* ``dynamic_pooled_db``: ``DynamicPooledDB`` with dynamic scaling
* ``health_check_pooled_db``: ``HealthCheckPooledDB`` with health checks
* ``resource_allocation_pooled_db``: ``ResourceAllocationPooledDB``
  with configurable allocation strategies
* ``performance_optimized_pooled_db``: ``PerformanceOptimizedPooledDB``
  with performance monitoring and tuning

All main classes can also be imported directly from the ``dbutils``
package, e.g. ``from dbutils import PooledDB, PersistentDB``.

SteadyDB
--------

``SteadyDBConnection`` "hardens" an arbitrary DB-API 2 connection:
the connection is transparently reopened when it is closed, when the
database connection is lost, or when it has been used too often.

::

    from dbutils.steady_db import connect

    db = connect(pgdb, 10000, ['set datestyle to german'],
                 host='localhost', database='mydb')
    cursor = db.cursor()
    cursor.execute('select * from users')
    rows = cursor.fetchall()
    cursor.close()
    db.close()

Parameters:

``creator``
    A DB-API 2 module or a function returning new connections.
``maxusage``
    Maximum number of uses of a single connection (0 or None = unlimited).
    When the limit is reached, the connection is reset and reopened.
``setsession``
    A list of SQL commands for preparing the session; these commands
    are replayed after every reconnect.
``failures``
    Exception class(es) for which the failover (retry with a new
    connection) shall be activated.
``ping``
    When to check the connection: 0 = never, 1 = when requested,
    2 = when a cursor is created, 4 = when a query is executed,
    7 = always (bit combinations are allowed).
``closeable``
    Whether ``close()`` really closes the connection (default True);
    it will be reopened transparently on the next use.

Steady connections support transactions via ``begin()``, ``commit()``
and ``rollback()``, and can be used as context managers (committing on
success, rolling back on error).

PersistentDB
------------

``PersistentDB`` provides thread-affine connections: the same thread
always gets the same connection, while different threads get different
connections.  Connections are never shared between threads.

::

    from dbutils.persistent_db import PersistentDB

    persist = PersistentDB(pgdb, 1000, database='mydb')
    db = persist.connection()
    cursor = db.cursor()
    cursor.execute('select * from users')
    cursor.close()
    db.close()  # silently ignored unless closeable=True

In addition to the SteadyDB parameters, ``PersistentDB`` accepts
``threadlocal`` (an alternative thread-local data class) and
``closeable`` (default False).  ``steady_connection()`` returns a
non-persistent steady connection; ``dedicated_connection()`` is an
alias for ``connection()``.

PooledDB
--------

``PooledDB`` manages a pool of steady connections with idle caching,
optional connection sharing, hard limits and blocking waits.

::

    from dbutils.pooled_db import PooledDB

    pool = PooledDB(
        creator=pgdb,
        mincached=5, maxcached=20, maxshared=10, maxconnections=50,
        blocking=True, maxusage=1000,
        setsession=['set datestyle to german'],
        reset=True, ping=1,
        database='mydb', user='user', password='pass')

    db = pool.connection()           # possibly shared connection
    dedicated = pool.dedicated_connection()
    cursor = db.cursor()
    cursor.execute('select * from users')
    cursor.close()
    db.close()                       # return to the pool

Parameters:

``mincached``
    Initial number of idle connections.
``maxcached``
    Maximum number of idle connections (0 = unlimited).
``maxshared``
    Maximum number of shared connections (0 = all dedicated).
    Sharing requires a DB-API 2 module with ``threadsafety >= 2``.
``maxconnections``
    Maximum number of connections generally allowed (0 = unlimited).
``blocking``
    Wait for a free connection instead of raising
    ``TooManyConnectionsError`` when the limit is reached.
``reset``
    True: always roll back when a connection is returned to the pool;
    False: only roll back transactions started with ``begin()``.

The pool state can be inspected via ``pool._idle_cache`` (idle
connections) and ``pool._shared_cache`` (shared connections).

SimplePooledDB
--------------

A lightweight pool with a completely transparent interface::

    from dbutils.simple_pooled_db import PooledDB

    dbpool = PooledDB(pgdb, 5, host='localhost', database='mydb')
    db = dbpool.connection()
    cursor = db.cursor()
    cursor.execute('select * from users')
    cursor.close()
    db.close()  # automatically returned to the pool

All attributes and methods are delegated to the underlying connection;
``close()`` returns it to the pool.  ``getConnection()`` is an alias
for ``connection()``.

PostgreSQL modules
------------------

``SteadyPgConnection`` hardens classic PyGreSQL (``pg.DB``) connections::

    from dbutils.steady_pg import SteadyPgConnection

    db = SteadyPgConnection(10, ['set timezone to UTC'], dbname='mydb')
    print(db.query('select current_database()'))
    db.begin()
    db.query('select 1')
    db.commit()
    db.reopen()
    db.close()

``PersistentPg``, ``PooledPg`` and ``SimplePooledPg`` provide the same
functionality as their DB-API 2 counterparts, using the ``pgdb``
module internally.

Advanced pools
--------------

``DynamicPooledDB`` can grow and shrink at runtime::

    pool.dynamic_expand()
    pool.dynamic_shrink()
    pool.auto_cleanup()
    pool.dynamic_adjust_config(mincached=10, maxcached=30)

``HealthCheckPooledDB`` monitors connection health::

    pool.health_check()          # revive dead idle connections
    pool.auto_cleanup_invalid()  # remove dead idle connections
    report = pool.health_report()

``ResourceAllocationPooledDB`` supports allocation strategies::

    pool.set_allocation_strategy('efficient')  # or 'fair'
    pool.set_priority('high')
    pool.ensure_fairness()
    pool.optimize_efficiency()
    pool.dynamic_adjust_strategy()

``PerformanceOptimizedPooledDB`` measures and tunes performance::

    report = pool.performance_report()
    pool.optimize_connection_acquisition()
    pool.optimize_cache_strategy()
    pool.optimize_concurrency()
    pool.set_performance_tuning_config(
        acquisition_timeout=10, release_timeout=5)

Exceptions
----------

* ``PooledDBError``, ``NotSupportedError``, ``InvalidConnectionError``,
  ``TooManyConnectionsError`` (``pooled_db``)
* ``PersistentDBError``, ``NotSupportedError`` (``persistent_db``)
* ``SteadyDBError``, ``InvalidCursorError`` (``steady_db``)
* ``PooledPgError`` and friends (``pooled_pg``),
  ``PersistentPgError`` (``persistent_pg``)

``NotSupportedError`` is raised when the database module is not
thread-safe (``threadsafety == 0``).

Installation
------------

::

    pip install .            # basic installation
    pip install ".[pg]"      # with PyGreSQL for PostgreSQL
    pip install ".[dev]"     # with all development tools

Requirements: Python >= 3.7, <= 3.13; setuptools >= 77 for building;
optionally PyGreSQL >= 5, docutils >= 0.18, pytest >= 7, ruff >= 0.0.284.
