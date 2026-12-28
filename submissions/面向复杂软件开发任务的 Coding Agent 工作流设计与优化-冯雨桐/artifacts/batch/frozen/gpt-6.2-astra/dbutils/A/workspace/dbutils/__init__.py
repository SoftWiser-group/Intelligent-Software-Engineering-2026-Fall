"""Connection managers for DB-API drivers and classic PyGreSQL."""
from .dynamic_pooled_db import DynamicPooledDB
from .health_check_pooled_db import HealthCheckPooledDB
from .performance_optimized_pooled_db import PerformanceOptimizedPooledDB
from .persistent_db import PersistentDB, PersistentDBError, local
from .persistent_pg import PersistentPg
from .pooled_db import (InvalidConnectionError, NotSupportedError, PooledDB,
                        PooledDBError, SharedDBConnection, TooManyConnectionsError)
from .pooled_pg import PooledPg
from .resource_allocation_pooled_db import ResourceAllocationPooledDB
from .simple_pooled_db import SimplePooledDB
from .simple_pooled_pg import SimplePooledPg
from .steady_db import (SteadyDB, SteadyDBConnection, SteadyDBCursor,
                        SteadyDBError, connect)
from .steady_pg import SteadyPg, SteadyPgConnection

__version__ = '1.0.0'
__all__ = [
    'DynamicPooledDB', 'HealthCheckPooledDB', 'InvalidConnectionError',
    'NotSupportedError', 'PerformanceOptimizedPooledDB', 'PersistentDB',
    'PersistentDBError', 'PersistentPg', 'PooledDB', 'PooledDBError', 'PooledPg',
    'ResourceAllocationPooledDB', 'SharedDBConnection', 'SimplePooledDB',
    'SimplePooledPg', 'SteadyDB', 'SteadyDBConnection', 'SteadyDBCursor',
    'SteadyDBError', 'SteadyPg', 'SteadyPgConnection', 'TooManyConnectionsError',
    '__version__', 'connect', 'local',
]
