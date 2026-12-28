DBUtils Changelog
=================

Version 3.1.0 (2026)
--------------------

* Complete implementation of the DBUtils connection management suite.
* ``SteadyDB``: hardened DB-API 2 connections with automatic reconnect,
  usage limits, session preparation and failover handling.
* ``PersistentDB``: thread-affine persistent connections.
* ``PooledDB``: connection pool with idle caching, sharing strategies,
  blocking waits and connection limits.
* ``SimplePooledDB``: lightweight pool with transparent interface.
* PostgreSQL modules: ``SteadyPg``, ``PersistentPg``, ``PooledPg``,
  ``SimplePooledPg`` for the classic PyGreSQL API and DB-API 2.
* New advanced pools: ``DynamicPooledDB`` (dynamic scaling),
  ``HealthCheckPooledDB`` (health checks and reports),
  ``ResourceAllocationPooledDB`` (fair/efficient allocation strategies),
  ``PerformanceOptimizedPooledDB`` (performance monitoring and tuning).
* Unified package entry point: all main classes can be imported
  directly via ``from dbutils import ...``.
* Installable package with ``pyproject.toml`` (setuptools >= 77),
  supporting Python >= 3.7, <= 3.13.
* Complete examples and documentation.

Version 3.0.0
-------------

* Dropped support for Python 2; Python 3 only.
* Renamed modules to lowercase names with underscores
  (``PooledDB`` -> ``pooled_db`` etc.).

Version 2.0.0
-------------

* Added support for Python 3 while keeping Python 2 compatibility.

Version 1.0.0
-------------

* Initial release of the DBUtils suite with SteadyDB, PersistentDB,
  PooledDB, SimplePooledDB and the PostgreSQL specific modules.
