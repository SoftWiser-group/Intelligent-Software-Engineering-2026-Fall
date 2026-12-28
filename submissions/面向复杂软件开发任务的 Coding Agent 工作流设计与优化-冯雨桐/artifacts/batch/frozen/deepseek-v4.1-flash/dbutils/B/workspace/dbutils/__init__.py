"""DBUtils - database connection management for Python.

DBUtils provides stable, persistent, pooled and thread-affine database
connections for DB-API 2 compatible database modules and for classic
PyGreSQL.
"""

__version__ = "3.1.0"
version_info = (3, 1, 0)

from . import steady_db
from . import persistent_db
from . import pooled_db
from . import simple_pooled_db
from . import steady_pg
from . import persistent_pg
from . import pooled_pg
from . import simple_pooled_pg

from .steady_db import (
    SteadyDBConnection,
    SteadyDBCursor,
    SteadyDBError,
    connect as steady_connect,
)
from .persistent_db import PersistentDB, PersistentDBError, local
from .pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    SharedDBConnection,
    TooManyConnectionsError,
)
from .simple_pooled_db import (
    PooledDB as SimplePooledDB,
    PooledDBConnection as SimplePooledDBConnection,
)
from .steady_pg import SteadyPgConnection, SteadyPgError
from .persistent_pg import PersistentPg
from .pooled_pg import PooledPg
from .simple_pooled_pg import PooledPg as SimplePooledPg
from .dynamic_pooled_db import DynamicPooledDB
from .health_check_pooled_db import HealthCheckPooledDB
from .resource_allocation_pooled_db import ResourceAllocationPooledDB
from .performance_optimized_pooled_db import PerformanceOptimizedPooledDB

__all__ = [
    "__version__",
    "version_info",
    "steady_db",
    "persistent_db",
    "pooled_db",
    "simple_pooled_db",
    "steady_pg",
    "persistent_pg",
    "pooled_pg",
    "simple_pooled_pg",
    "SteadyDBConnection",
    "SteadyDBCursor",
    "SteadyDBError",
    "steady_connect",
    "PersistentDB",
    "PersistentDBError",
    "local",
    "PooledDB",
    "PooledDBError",
    "NotSupportedError",
    "InvalidConnectionError",
    "TooManyConnectionsError",
    "SharedDBConnection",
    "SimplePooledDB",
    "SimplePooledDBConnection",
    "SteadyPgConnection",
    "SteadyPgError",
    "PersistentPg",
    "PooledPg",
    "SimplePooledPg",
    "DynamicPooledDB",
    "HealthCheckPooledDB",
    "ResourceAllocationPooledDB",
    "PerformanceOptimizedPooledDB",
]
