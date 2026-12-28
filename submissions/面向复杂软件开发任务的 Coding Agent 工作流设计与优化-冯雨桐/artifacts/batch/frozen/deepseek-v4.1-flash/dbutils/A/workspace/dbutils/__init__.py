"""DBUtils - robust database connection management.

DBUtils provides persistent, pooled, and hardened database connections
for multi-threaded Python applications.
"""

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
    InvalidConnectionError as SteadyInvalidConnectionError,
    SteadyDBConnection,
    SteadyDBCursor,
    SteadyDBError,
)
from .steady_db import connect as steady_db_connect
from .steady_pg import SteadyPg, SteadyPgConnection

__version__ = "3.1.0"
__version_info__ = (3, 1, 0)

__all__ = [
    "__version__",
    "__version_info__",
    "DynamicPooledDB",
    "HealthCheckPooledDB",
    "InvalidConnectionError",
    "NotSupportedError",
    "PerformanceOptimizedPooledDB",
    "PersistentDB",
    "PersistentDBError",
    "PersistentPg",
    "PooledDB",
    "PooledDBError",
    "PooledDedicatedDBConnection",
    "PooledPg",
    "PooledSharedDBConnection",
    "ResourceAllocationPooledDB",
    "SharedDBConnection",
    "SimplePooledDB",
    "SimplePooledPg",
    "SteadyDBConnection",
    "SteadyDBCursor",
    "SteadyDBError",
    "SteadyInvalidConnectionError",
    "SteadyPg",
    "SteadyPgConnection",
    "TooManyConnectionsError",
    "local",
    "steady_db_connect",
]
