=================
 DBUtils for Python
=================

DBUtils is a Python library for multi-threaded database connection
management.  It provides stable, persistent and pooled connections for
DB-API 2 compatible database modules.

Overview
========

The library contains four generic connection management classes:

``PooledDB``
    A thread-safe pool of reusable DB-API 2 connections.  Connections are
    returned to the pool by calling their ``close()`` method.  The pool can
    keep a number of idle connections, share connections, limit the total
    number of connections and block when the limit has been reached.

``PersistentDB``
    Keeps a connection open for every thread and always hands the same
    connection back to that thread.  This is useful for application servers
    where requests are processed by a pool of worker threads.

``SteadyDB``
    A hardened connection.  It transparently reopens the underlying
    connection when it has become invalid, was closed, or has reached the
    configured maximum number of uses.

``SimplePooledDB``
    A small, transparent connection pool without reset or reconnection
    logic.  Its only job is to hand connections out and take them back when
    ``close()`` is called.

PostgreSQL modules
==================

``PersistentPg``, ``PooledPg``, ``SteadyPgConnection`` and ``PooledPg``
(from ``simple_pooled_pg``) provide the same functionality for the classic
PyGreSQL interface.

Connection pools
================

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
    )

    db = pool.connection()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users")
        rows = cursor.fetchall()
        cursor.close()
    finally:
        db.close()

The ``ping`` argument selects when a connection is checked: ``0`` never,
``1`` on request, ``2`` when a cursor is created and ``4`` when a query is
executed.  Values can be combined.

Pool specializations
====================

``DynamicPooledDB`` can grow and shrink its idle cache and change its
configuration at runtime with ``dynamic_expand()``, ``dynamic_shrink()``,
``auto_cleanup()`` and ``dynamic_adjust_config()``.

``HealthCheckPooledDB`` provides ``health_check()``,
``auto_cleanup_invalid()`` and ``health_report()``.  Its report contains
``valid_connections`` and ``invalid_connections`` counts.

``ResourceAllocationPooledDB`` exposes allocation policy switches:
``set_allocation_strategy()``, ``set_priority()``, ``ensure_fairness()``,
``optimize_efficiency()`` and ``dynamic_adjust_strategy()``.

``PerformanceOptimizedPooledDB`` measures acquisition and release times and
provides ``performance_report()`` plus optimization and tuning methods.

Persistent connections
======================

.. code-block:: python

    import pgdb
    from dbutils.persistent_db import PersistentDB

    persist = PersistentDB(pgdb, maxusage=1000,
                           setsession=["set timezone to UTC"])

    db1 = persist.connection()
    db2 = persist.connection()
    assert db1 is db2

Steady connections
==================

.. code-block:: python

    from dbutils.steady_db import connect

    db = connect(pgdb, maxusage=10000, host="localhost", database="mydb")
    with db as con:
        con.cursor().execute("SELECT * FROM users")

Exceptions
==========

``PooledDBError`` is the base class of ``NotSupportedError``,
``InvalidConnectionError`` and ``TooManyConnectionsError``.
``PersistentDBError``, ``SteadyDBError`` and ``SteadyPgError`` cover the
other modules.
