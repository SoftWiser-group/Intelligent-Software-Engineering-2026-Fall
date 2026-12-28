"""The DBUtils main package.

DBUtils provides steady, persistent and pooled database connections
for multi-threaded environments.

The main classes can be imported directly from this package, e.g.
``from dbutils import PooledDB``.  They are loaded lazily, so that
importing the package does not require PyGreSQL to be installed unless
one of the PostgreSQL specific classes is actually used.
"""

from importlib import import_module

__version__ = '3.1.0'

__all__ = [
    '__version__',
    # modules
    'persistent_db', 'persistent_pg', 'pooled_db', 'pooled_pg',
    'simple_pooled_db', 'simple_pooled_pg', 'steady_db', 'steady_pg',
    # classes and functions
    'InvalidConnectionError', 'NotSupportedError', 'PooledDB',
    'PooledDBError', 'SharedDBConnection', 'TooManyConnectionsError',
    'PersistentDB', 'PersistentDBError', 'local',
    'SteadyDBConnection', 'SteadyDBCursor', 'SteadyDBError', 'connect',
    'PersistentPg', 'PooledPg', 'SteadyPgConnection', 'SteadyPgError',
]

# map of exported names to the modules defining them
_exports = {
    'InvalidConnectionError': 'pooled_db',
    'NotSupportedError': 'pooled_db',
    'PooledDB': 'pooled_db',
    'PooledDBError': 'pooled_db',
    'SharedDBConnection': 'pooled_db',
    'TooManyConnectionsError': 'pooled_db',
    'PersistentDB': 'persistent_db',
    'PersistentDBError': 'persistent_db',
    'local': 'persistent_db',
    'SteadyDBConnection': 'steady_db',
    'SteadyDBCursor': 'steady_db',
    'SteadyDBError': 'steady_db',
    'connect': 'steady_db',
    'PersistentPg': 'persistent_pg',
    'PooledPg': 'pooled_pg',
    'SteadyPgConnection': 'steady_pg',
    'SteadyPgError': 'steady_pg',
}

_modules = {
    'persistent_db', 'persistent_pg', 'pooled_db', 'pooled_pg',
    'simple_pooled_db', 'simple_pooled_pg', 'steady_db', 'steady_pg',
    'dynamic_pooled_db', 'health_check_pooled_db',
    'resource_allocation_pooled_db', 'performance_optimized_pooled_db',
}


def __getattr__(name):
    """Load exported classes and submodules on first access."""
    if name in _exports:
        value = getattr(import_module(f'.{_exports[name]}', __name__), name)
    elif name in _modules:
        value = import_module(f'.{name}', __name__)
    else:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(__all__) | _modules)
