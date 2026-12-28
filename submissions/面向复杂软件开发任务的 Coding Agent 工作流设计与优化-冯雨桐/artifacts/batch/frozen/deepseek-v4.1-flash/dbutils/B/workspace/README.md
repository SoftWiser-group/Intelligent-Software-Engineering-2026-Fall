# DBUtils

DBUtils is a Python library for **multi-threaded database connection
management**.  It provides stable, persistent and pooled database
connections for DB-API 2 compatible database modules and for the classic
PyGreSQL interface.

The library is suitable for application servers and other multi-threaded
programs that need efficient and reliable database access.

## Features

* `PooledDB` -- a thread-safe pool of reusable DB-API 2 connections.
* `PersistentDB` -- thread-affine connections that stay open between requests.
* `SteadyDB` -- hardened connections that transparently reconnect when the
  database goes away or when a connection reaches its usage limit.
* `SimplePooledDB` -- a lightweight pool with a completely transparent
  connection-returning `close()` method.
* PostgreSQL specific wrappers: `PersistentPg`, `PooledPg`, `SteadyPg` and
  `SimplePooledPg`.
* Optional pool specializations: `DynamicPooledDB`, `HealthCheckPooledDB`,
  `ResourceAllocationPooledDB` and `PerformanceOptimizedPooledDB`.

## Installation

```console
pip install DBUtils
```

PyGreSQL is an optional dependency and is only required for the
PostgreSQL-specific modules:

```console
pip install "DBUtils[pg]"
```

## Quick start

### Pooled connections

```python
import pgdb
from dbutils.pooled_db import PooledDB

pool = PooledDB(
    creator=pgdb,
    mincached=5,
    maxcached=20,
    maxshared=10,
    maxconnections=50,
    blocking=True,
    maxusage=1000,
    setsession=["set datestyle to german"],
    ping=1,
)

db = pool.connection()
try:
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users")
    rows = cursor.fetchall()
    cursor.close()
finally:
    db.close()  # return the connection to the pool
```

### Persistent connections

```python
import pgdb
from dbutils.persistent_db import PersistentDB

persist = PersistentDB(
    creator=pgdb,
    maxusage=1000,
    setsession=["set timezone to UTC"],
    ping=2,
    closeable=False,
)

db = persist.connection()  # same thread -> same connection
cursor = db.cursor()
cursor.execute("SELECT * FROM users")
cursor.close()
```

### Steady connections

```python
import pgdb
from dbutils.steady_db import connect

db = connect(
    pgdb,
    maxusage=10000,
    setsession=["set datestyle to german"],
    host="localhost",
    database="mydb",
)

with db as con:
    con.cursor().execute("SELECT * FROM users")
# committed on successful exit
```

### Simple pool

```python
import pgdb
from dbutils.simple_pooled_db import PooledDB

dbpool = PooledDB(pgdb, 5, host="localhost", database="mydb")
db = dbpool.connection()
try:
    db.cursor().execute("SELECT * FROM users")
finally:
    db.close()  # automatically returns the connection to the pool
```

## Pool specializations

The specialized pools all inherit the normal `PooledDB` behavior:

```python
from dbutils.dynamic_pooled_db import DynamicPooledDB
from dbutils.health_check_pooled_db import HealthCheckPooledDB
from dbutils.performance_optimized_pooled_db import PerformanceOptimizedPooledDB
from dbutils.resource_allocation_pooled_db import ResourceAllocationPooledDB

dynamic = DynamicPooledDB(pgdb, mincached=5, maxcached=20)
dynamic.dynamic_expand()
dynamic.auto_cleanup()

health = HealthCheckPooledDB(pgdb, mincached=5, health_check_interval=60)
health.health_check()
report = health.health_report()  # valid_connections / invalid_connections

optimized = PerformanceOptimizedPooledDB(pgdb, performance_optimization=True)
optimized.optimize_connection_acquisition()
print(optimized.performance_report())

policy = ResourceAllocationPooledDB(pgdb, allocation_strategy="fair")
policy.set_allocation_strategy("efficient")
policy.set_priority("high")
```

## Package entry point

All main classes can also be imported directly from the package:

```python
from dbutils import (
    PooledDB, PersistentDB, SteadyDBConnection, SharedDBConnection,
    InvalidConnectionError, NotSupportedError, TooManyConnectionsError,
    SteadyPgConnection, PersistentPg, PooledPg, SimplePooledPg,
)
```

## Documentation

See the `docs` directory for the user guide, PostgreSQL notes and the
changelog.

## License

MIT -- see `LICENSE`.
