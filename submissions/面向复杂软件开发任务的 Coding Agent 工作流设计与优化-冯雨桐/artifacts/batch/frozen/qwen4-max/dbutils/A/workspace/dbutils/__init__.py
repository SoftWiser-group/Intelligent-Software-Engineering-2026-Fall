"""DBUtils - database connections for multi-threaded environments.

DBUtils is a suite of Python modules allowing to connect safely and
efficiently between a threaded application and a database:

* SteadyDB: hardened DB-API 2 connections with automatic reconnect
* PersistentDB: thread-affine persistent DB-API 2 connections
* PooledDB: a pool of steady, thread-safe DB-API 2 connections
* SimplePooledDB: a very simple DB-API 2 connection pool
* SteadyPg, PersistentPg, PooledPg, SimplePooledPg: the same for the
  classic PyGreSQL PostgreSQL interface
* DynamicPooledDB, HealthCheckPooledDB, ResourceAllocationPooledDB,
  PerformanceOptimizedPooledDB: pools with advanced features

All main classes can be imported directly from this package::

    from dbutils import PooledDB, PersistentDB, SteadyDBConnection

or from the individual modules::

    from dbutils.pooled_db import PooledDB
    from dbutils.persistent_db import PersistentDB, local
    from dbutils.steady_db import connect

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from . import simple_pooled_db, simple_pooled_pg
from .dynamic_pooled_db import DynamicPooledDB
from .health_check_pooled_db import HealthCheckPooledDB
from .performance_optimized_pooled_db import PerformanceOptimizedPooledDB
from .persistent_db import PersistentDB, PersistentDBError, local
from .persistent_pg import PersistentPg
from .pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    PooledDedicatedDBConnection,
    PooledSharedDBConnection,
    SharedDBConnection,
    TooManyConnectionsError,
)
from .pooled_pg import PooledPg
from .resource_allocation_pooled_db import ResourceAllocationPooledDB
from .simple_pooled_db import PooledDB as SimplePooledDB
from .simple_pooled_pg import PooledPg as SimplePooledPg
from .steady_db import (
    InvalidCursorError,
    SteadyDBConnection,
    SteadyDBCursor,
    SteadyDBError,
    connect,
)
from .steady_pg import SteadyPgConnection

__version__ = '3.1.0'

__all__ = [
    'DynamicPooledDB',
    'HealthCheckPooledDB',
    'InvalidConnectionError',
    'InvalidCursorError',
    'NotSupportedError',
    'PerformanceOptimizedPooledDB',
    'PersistentDB',
    'PersistentDBError',
    'PersistentPg',
    'PooledDB',
    'PooledDBError',
    'PooledDedicatedDBConnection',
    'PooledPg',
    'PooledSharedDBConnection',
    'ResourceAllocationPooledDB',
    'SharedDBConnection',
    'SimplePooledDB',
    'SimplePooledPg',
    'SteadyDBConnection',
    'SteadyDBCursor',
    'SteadyDBError',
    'SteadyPgConnection',
    'TooManyConnectionsError',
    '__version__',
    'connect',
    'local',
    'simple_pooled_db',
    'simple_pooled_pg',
]
