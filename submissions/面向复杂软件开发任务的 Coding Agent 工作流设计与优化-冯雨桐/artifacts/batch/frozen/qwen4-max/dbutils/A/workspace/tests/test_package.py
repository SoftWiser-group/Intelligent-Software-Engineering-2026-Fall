"""Tests for the package entry point and public API (spec node 8/core)."""

import dbutils


def test_version():
    assert isinstance(dbutils.__version__, str)
    assert dbutils.__version__.count('.') >= 1


def test_main_imports():
    from dbutils import (  # noqa: F401
        InvalidConnectionError,
        NotSupportedError,
        PersistentDB,
        PooledDB,
        SharedDBConnection,
        SteadyPgConnection,
        TooManyConnectionsError,
        local,
    )


def test_module_imports():
    from dbutils.persistent_pg import PersistentPg  # noqa: F401
    from dbutils.pooled_db import (  # noqa: F401
        InvalidConnectionError,
        NotSupportedError,
        PersistentDB,
        PooledDB,
        SharedDBConnection,
        TooManyConnectionsError,
        local,
    )
    from dbutils.pooled_pg import (  # noqa: F401
        InvalidConnectionError,
        PooledPg,
        TooManyConnectionsError,
    )
    from dbutils.steady_pg import SteadyPgConnection  # noqa: F401
    from dbutils import simple_pooled_db, simple_pooled_pg  # noqa: F401
    from dbutils.steady_db import (  # noqa: F401
        SteadyDBConnection,
        SteadyDBCursor,
    )
    from dbutils.steady_db import connect as steady_db_connect  # noqa: F401
    from dbutils.persistent_db import local  # noqa: F401


def test_advanced_imports():
    from dbutils.dynamic_pooled_db import DynamicPooledDB  # noqa: F401
    from dbutils.health_check_pooled_db import HealthCheckPooledDB  # noqa: F401
    from dbutils.resource_allocation_pooled_db import (  # noqa: F401
        ResourceAllocationPooledDB,
    )
    from dbutils.performance_optimized_pooled_db import (  # noqa: F401
        PerformanceOptimizedPooledDB,
    )


def test_all_exports():
    for name in dbutils.__all__:
        assert hasattr(dbutils, name), name


def test_star_import():
    namespace = {}
    exec('from dbutils import *', namespace)  # noqa: S102
    assert 'PooledDB' in namespace
    assert 'PersistentDB' in namespace
