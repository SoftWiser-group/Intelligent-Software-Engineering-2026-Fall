"""DBUtils: database connections for multi-threaded environments."""

__version__ = '3.1.0'

# The PyGreSQL based modules import the optional 'pg' module lazily,
# so all of these imports work without PyGreSQL installed.
from . import (  # noqa: E402
    persistent_db,
    persistent_pg,
    pooled_db,
    pooled_pg,
    simple_pooled_db,
    simple_pooled_pg,
    steady_db,
    steady_pg,
)
from .persistent_db import PersistentDB, PersistentDBError, local  # noqa: E402
from .persistent_pg import PersistentPg  # noqa: E402
from .pooled_db import (  # noqa: E402
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    SharedDBConnection,
    TooManyConnectionsError,
)
from .pooled_pg import PooledPg  # noqa: E402
from .steady_db import (  # noqa: E402
    SteadyDBConnection,
    SteadyDBCursor,
    SteadyDBError,
)
from .steady_pg import SteadyPgConnection  # noqa: E402

__all__ = [
    '__version__',
    'InvalidConnectionError', 'NotSupportedError', 'PersistentDB',
    'PersistentDBError', 'PersistentPg', 'PooledDB', 'PooledDBError',
    'PooledPg', 'SharedDBConnection', 'SteadyDBConnection',
    'SteadyDBCursor', 'SteadyDBError', 'SteadyPgConnection',
    'TooManyConnectionsError', 'local',
    'persistent_db', 'persistent_pg', 'pooled_db', 'pooled_pg',
    'simple_pooled_db', 'simple_pooled_pg', 'steady_db', 'steady_pg',
]
