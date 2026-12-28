Changelog
=========

Version 3.1.0
-------------

* Added the hardened ``SteadyDBConnection`` and ``SteadyDBCursor`` classes.
* Added ``PooledDB`` with idle and shared connection caches, blocking
  acquisition, usage limits, session setup, reset, and ping controls.
* Added ``PersistentDB`` with thread-affine connections.
* Added the simple transparent pool.
* Added classic PyGreSQL wrappers: ``PersistentPg``, ``PooledPg``,
  ``SteadyPgConnection``, and ``SimplePooledPg``.
* Added dynamic pooling, health checks, resource allocation policies, and
  performance monitoring helpers.
* Added a complete ``pyproject.toml`` package definition and documentation.
