DBUtils Changelog
=================

Version 3.1.0
-------------

* Complete DB-API 2 stack: ``steady_db``, ``persistent_db``,
  ``pooled_db``, ``simple_pooled_db``.
* Classic PyGreSQL stack: ``steady_pg``, ``persistent_pg``,
  ``pooled_pg``, ``simple_pooled_pg`` (PyGreSQL imported lazily).
* Extension pools: ``DynamicPooledDB``, ``HealthCheckPooledDB``,
  ``ResourceAllocationPooledDB``, ``PerformanceOptimizedPooledDB``.
* Installable packaging via ``pyproject.toml`` (setuptools>=77,
  Python>=3.7,<=3.13) with optional extras for PyGreSQL>=5,
  docutils>=0.18, pytest>=7 and ruff>=0.0.284.
* Unified package entry ``dbutils`` re-exporting the main classes
  with lazy loading of the optional modules.
