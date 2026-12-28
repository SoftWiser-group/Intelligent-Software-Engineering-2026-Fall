"""Thread-affine, steady, and pooled database connections."""

from .dynamic_pooled_db import DynamicPooledDB
from .health_check_pooled_db import HealthCheckPooledDB
from .performance_optimized_pooled_db import (
    AcquisitionTimeoutError,
    PerformanceOptimizedPooledDB,
)
from .persistent_db import PersistentDB, PersistentDBError, local
from .persistent_pg import PersistentPg, PersistentPgError
from .pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    SharedDBConnection,
    TooManyConnectionsError,
)
from .pooled_pg import PooledPg, PooledPgError
from .resource_allocation_pooled_db import ResourceAllocationPooledDB
from .simple_pooled_db import SimplePooledDB
from .simple_pooled_pg import SimplePooledPg
from .steady_db import (
    InvalidCursorError,
    SteadyDB,
    SteadyDBConnection,
    SteadyDBCursor,
    SteadyDBError,
    connect,
)
from .steady_pg import SteadyPg, SteadyPgConnection, SteadyPgError

__version__ = '1.0.0'

__all__ = [
    'AcquisitionTimeoutError',
    'DynamicPooledDB',
    'HealthCheckPooledDB',
    'InvalidConnectionError',
    'InvalidCursorError',
    'NotSupportedError',
    'PerformanceOptimizedPooledDB',
    'PersistentDB',
    'PersistentDBError',
    'PersistentPg',
    'PersistentPgError',
    'PooledDB',
    'PooledDBError',
    'PooledPg',
    'PooledPgError',
    'ResourceAllocationPooledDB',
    'SharedDBConnection',
    'SimplePooledDB',
    'SimplePooledPg',
    'SteadyDB',
    'SteadyDBConnection',
    'SteadyDBCursor',
    'SteadyDBError',
    'SteadyPg',
    'SteadyPgConnection',
    'SteadyPgError',
    'TooManyConnectionsError',
    'connect',
    'local',
]
