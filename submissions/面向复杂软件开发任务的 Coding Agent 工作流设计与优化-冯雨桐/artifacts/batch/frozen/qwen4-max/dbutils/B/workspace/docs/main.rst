DBUtils - Database connections for multi-threaded environments
==============================================================

:Version: 3.1.0
:License: MIT

.. contents:: Table of contents

Synopsis
--------

DBUtils is a suite of Python modules allowing DB-API 2 database
connections to be reused in multi-threaded environments.  It provides
persistent (thread-affine) connections and connection pools, hardened
against connection loss and usage limits, suitable for application
servers and other high-concurrency environments.

Modules
-------

DB-API 2 based modules (work with any DB-API 2 compliant driver):

* ``dbutils.steady_db`` - hardened connections with automatic
  reconnection, usage limits, session preparation and failover.
* ``dbutils.persistent_db`` - persistent, thread-affine connections.
* ``dbutils.pooled_db`` - a full-featured connection pool with sharing,
  caching, blocking and reset strategies.
* ``dbutils.simple_pooled_db`` - a lightweight, transparent pool.

Classic PyGreSQL (``pg``) based modules for PostgreSQL:

* ``dbutils.steady_pg`` - ``SteadyPgConnection``
* ``dbutils.persistent_pg`` - ``PersistentPg``
* ``dbutils.pooled_pg`` - ``PooledPg``
* ``dbutils.simple_pooled_pg`` - ``PooledPg``

Extension pools (subclasses of ``PooledDB``):

* ``dbutils.dynamic_pooled_db`` - ``DynamicPooledDB`` with dynamic
  expansion, shrinking, cleanup and runtime reconfiguration.
* ``dbutils.health_check_pooled_db`` - ``HealthCheckPooledDB`` with
  periodic health checks, invalid-connection cleanup and reports.
* ``dbutils.resource_allocation_pooled_db`` -
  ``ResourceAllocationPooledDB`` with fair/efficient allocation
  strategies and priorities.
* ``dbutils.performance_optimized_pooled_db`` -
  ``PerformanceOptimizedPooledDB`` with acquisition/release timing,
  performance reports and tuning configuration.

Installation
------------

::

    pip install .            # core library
    pip install .[pg]        # with PyGreSQL>=5 for the pg modules
    pip install .[docs]      # with docutils>=0.18 for the documentation
    pip install .[dev]       # with pytest>=7, ruff>=0.0.284 and more

Requires Python >= 3.7, <= 3.13.  The core package can be imported and
used without PyGreSQL; the ``pg`` based modules need PyGreSQL only when
connections are actually created.

Basic usage
-----------

Connection pool (``PooledDB``)::

    import pgdb  # any DB-API 2 compliant module
    from dbutils.pooled_db import PooledDB

    pool = PooledDB(pgdb, 5, database='mydb', user='user', password='pass')

    db = pool.connection()          # get a connection from the pool
    cursor = db.cursor()
    cursor.execute('select * from users')
    result = cursor.fetchall()
    cursor.close()
    db.close()                      # return the connection to the pool

Persistent connections (``PersistentDB``)::

    from dbutils.persistent_db import PersistentDB

    persist = PersistentDB(pgdb, 1000, database='mydb')

    db = persist.connection()       # the same thread always gets the same con
    cursor = db.cursor()
    cursor.execute('select * from users')
    result = cursor.fetchone()
    cursor.close()

    db.begin()                      # transaction management
    try:
        cursor = db.cursor()
        cursor.execute('insert into users values (?, ?)', ('John', 'Doe'))
        db.commit()
    except Exception:
        db.rollback()

Steady connections (``steady_db``)::

    from dbutils.steady_db import connect

    db = connect(pgdb, 10000, ['set datestyle to german'],
                 host='localhost', database='mydb')

    with db as con:                 # commits automatically on success
        con.cursor().execute('select * from users')

    db.close()
    cursor = db.cursor()            # transparently reconnects

Simple pool (``simple_pooled_db``)::

    from dbutils.simple_pooled_db import PooledDB

    dbpool = PooledDB(pgdb, 5, host='localhost', database='mydb')
    db = dbpool.connection()        # or dbpool.getConnection()
    cursor = db.cursor()
    cursor.execute('select * from users')
    cursor.close()
    db.close()                      # automatically returned to the pool

PostgreSQL with the classic PyGreSQL API::

    from dbutils.steady_pg import SteadyPgConnection

    db = SteadyPgConnection(maxusage=10, setsession=['set timezone to UTC'],
                            dbname='testdb', user='testuser')
    result = db.query('select test')
    db.begin()
    db.query('select test')
    db.commit()
    db.reopen()                     # reset usage counters
    db.close()
    db.query('select test1')        # automatically reconnects

Advanced configuration
----------------------

Recommended production pool configuration::

    pool = PooledDB(
        creator=pgdb,
        mincached=5,           # keep 5 connections warm
        maxcached=20,          # up to 20 idle connections
        maxshared=10,          # up to 10 shared connections
        maxconnections=50,     # up to 50 total connections
        blocking=True,         # block and wait when the limit is reached
        maxusage=1000,         # recycle a connection after 1000 uses
        setsession=['set datestyle to german'],
        ping=1)                # check the connection when fetched

Recommended persistent configuration for web applications::

    persist = PersistentDB(
        creator=pgdb,
        maxusage=5000,
        setsession=['set timezone to UTC'],
        ping=2,                # check when a cursor is created
        closeable=False)       # ignore close() calls

The ``ping`` parameter is a bitmask: 0 = never, 1 = when fetched from
the pool / requested, 2 = when a cursor is created, 4 = when a query is
executed, 7 = always.

Error handling
--------------

All pools define a hierarchy of exceptions::

    from dbutils.pooled_db import (
        PooledDBError, NotSupportedError,
        InvalidConnectionError, TooManyConnectionsError)

* ``NotSupportedError`` - the database module is not thread-safe.
* ``TooManyConnectionsError`` - the connection limit was exceeded
  (with ``blocking=False``).
* ``InvalidConnectionError`` - a closed pooled connection was used.

Connection loss is handled transparently: pass a ``failures`` exception
(or tuple of exceptions) to enable failover for driver-specific errors;
the connection is reopened and the operation retried once.

Extension pools
---------------

Dynamic scaling::

    from dbutils.dynamic_pooled_db import DynamicPooledDB

    pool = DynamicPooledDB(pgdb, mincached=5, maxcached=20)
    pool.dynamic_expand()                    # grow the pool
    pool.dynamic_shrink()                    # shrink the pool
    pool.auto_cleanup()                      # clean up idle connections
    pool.dynamic_adjust_config(mincached=10, maxcached=30)

Health checks::

    from dbutils.health_check_pooled_db import HealthCheckPooledDB

    pool = HealthCheckPooledDB(pgdb, mincached=5, health_check_interval=60)
    pool.health_check()                      # check and revive idle cons
    pool.auto_cleanup_invalid()              # discard invalid connections
    report = pool.health_report()            # dict with valid/invalid counts

Resource allocation::

    from dbutils.resource_allocation_pooled_db import ResourceAllocationPooledDB

    pool = ResourceAllocationPooledDB(pgdb, allocation_strategy='fair')
    pool.set_allocation_strategy('efficient')
    pool.set_priority('high')
    pool.ensure_fairness()
    pool.optimize_efficiency()
    pool.dynamic_adjust_strategy()

Performance optimization::

    from dbutils.performance_optimized_pooled_db import PerformanceOptimizedPooledDB

    pool = PerformanceOptimizedPooledDB(pgdb, performance_optimization=True)
    report = pool.performance_report()       # acquisition/release timings
    pool.optimize_connection_acquisition()
    pool.optimize_cache_strategy()
    pool.optimize_concurrency()
    pool.set_performance_tuning_config(acquisition_timeout=10, release_timeout=5)

Testing
-------

Run the test suite (no real database needed, mock drivers are used)::

    python -m pytest tests

Or via tox for multiple Python versions::

    tox
