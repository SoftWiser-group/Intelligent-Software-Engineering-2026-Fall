"""DBUtils - database connections for multi-threaded environments.

DBUtils is a suite of Python modules allowing to connect to databases
in a persistent or pooled way, suitable for multi-threaded application
servers and other high-concurrency environments.

The core DB-API 2 based modules are:

* steady_db: hardened connections with automatic reconnection
* persistent_db: persistent, thread-affine connections
* pooled_db: a full-featured connection pool
* simple_pooled_db: a lightweight, transparent connection pool

The classic PyGreSQL (pg) based variants (steady_pg, persistent_pg,
pooled_pg, simple_pooled_pg) are imported lazily so that the core
package can be used without having PyGreSQL installed.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from .persistent_db import PersistentDB, PersistentDBError, local
from .pooled_db import (
    InvalidConnectionError, NotSupportedError, PooledDB, PooledDBError,
    PooledDedicatedDBConnection, PooledSharedDBConnection,
    SharedDBConnection, TooManyConnectionsError)
from .steady_db import (
    InvalidCursorError, SteadyDBConnection, SteadyDBCursor, SteadyDBError,
    connect)

__version__ = '3.1.0'

__all__ = [
    'InvalidConnectionError', 'InvalidCursorError', 'NotSupportedError',
    'PersistentDB', 'PersistentDBError', 'PooledDB', 'PooledDBError',
    'PooledDedicatedDBConnection', 'PooledSharedDBConnection',
    'SharedDBConnection', 'SteadyDBConnection', 'SteadyDBCursor',
    'SteadyDBError', 'TooManyConnectionsError', 'connect', 'local',
    'SteadyPgConnection', 'PersistentPg', 'PooledPg', 'SimplePooledPg',
    'DynamicPooledDB', 'HealthCheckPooledDB', 'ResourceAllocationPooledDB',
    'PerformanceOptimizedPooledDB',
    'simple_pooled_db', 'simple_pooled_pg',
]

# Names that are resolved lazily (PostgreSQL modules need PyGreSQL,
# extension pools live in their own modules).
_lazy_imports = {
    'SteadyPgConnection': 'dbutils.steady_pg',
    'PersistentPg': 'dbutils.persistent_pg',
    'PooledPg': 'dbutils.pooled_pg',
    'SimplePooledPg': 'dbutils.simple_pooled_pg',
    'DynamicPooledDB': 'dbutils.dynamic_pooled_db',
    'HealthCheckPooledDB': 'dbutils.health_check_pooled_db',
    'ResourceAllocationPooledDB': 'dbutils.resource_allocation_pooled_db',
    'PerformanceOptimizedPooledDB':
        'dbutils.performance_optimized_pooled_db',
    'simple_pooled_db': 'dbutils.simple_pooled_db',
    'simple_pooled_pg': 'dbutils.simple_pooled_pg',
}


def __getattr__(name):
    """Lazily import optional modules and classes (PEP 562)."""
    module = _lazy_imports.get(name)
    if module is None:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    from importlib import import_module
    mod = import_module(module)
    if name in ('simple_pooled_db', 'simple_pooled_pg'):
        value = mod
    else:
        value = getattr(mod, name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(__all__))
