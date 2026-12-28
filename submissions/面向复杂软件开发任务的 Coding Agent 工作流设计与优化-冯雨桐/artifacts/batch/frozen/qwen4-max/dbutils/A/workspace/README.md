# DBUtils

DBUtils is a suite of Python modules providing **stable, persistent and
pooled database connections for multi-threaded environments**.  It is well
suited for application servers (such as Webware for Python), web
applications and multi-threaded data processing, where it delivers high
performance and optimal stability.

## Features

* **Connection pool management** (`PooledDB`) – automatic creation, reuse
  and destruction of database connections, with configurable idle cache,
  sharing strategies, hard limits and blocking waits.
* **Persistent connections** (`PersistentDB`) – thread-affinity connections:
  the same thread always uses the same connection.
* **Enhanced connection stability** (`SteadyDB`) – transparent automatic
  reconnection, even when the database restarts, with usage limits,
  session preparation commands and failover handling.
* **Simple pooling** (`SimplePooledDB`) – a lightweight pool with a fully
  transparent interface.
* **PostgreSQL support** – `PersistentPg`, `PooledPg`, `SteadyPg` and
  `SimplePooledPg` for the classic PyGreSQL API and the DB-API 2 interface.
* **Advanced pools** – `DynamicPooledDB` (dynamic scaling),
  `HealthCheckPooledDB` (health monitoring), `ResourceAllocationPooledDB`
  (allocation strategies) and `PerformanceOptimizedPooledDB` (performance
  monitoring and tuning).
* Works with any **DB-API 2** compliant database module
  (PyGreSQL/`pgdb`, `sqlite3`, `psycopg2`, `pymysql`, ...).

## Requirements

* Python >= 3.7, <= 3.13
* Optional: PyGreSQL >= 5 (for the PostgreSQL specific modules)
* Development: pytest >= 7, ruff >= 0.0.284, docutils >= 0.18,
  codespell >= 2.2.2, check-manifest >= 0.47, tox >= 4.10.0

## Installation

```sh
pip install .            # basic installation
pip install ".[pg]"      # with PostgreSQL support (PyGreSQL)
pip install ".[dev]"     # with all development tools
```

## Quick start

All main classes are available directly from the package:

```python
from dbutils import PooledDB, PersistentDB, SteadyDBConnection, connect
```

or from the individual modules:

```python
from dbutils.pooled_db import PooledDB
from dbutils.persistent_db import PersistentDB, local
from dbutils.steady_db import connect
```

### PooledDB – connection pool

```python
import pgdb  # any DB-API 2 module
from dbutils.pooled_db import PooledDB

pool = PooledDB(
    creator=pgdb,
    mincached=5,        # keep 5 connections warm
    maxcached=20,       # up to 20 idle connections
    maxshared=10,       # up to 10 shared connections
    maxconnections=50,  # up to 50 connections in total
    blocking=True,      # wait when the limit is reached
    maxusage=1000,      # recycle a connection after 1000 uses
    setsession=['set datestyle to german'],
    ping=1,             # check the connection when requested
    database='mydb', user='user', password='pass')

db = pool.connection()          # get a (possibly shared) connection
dedicated = pool.dedicated_connection()  # get a dedicated connection
cursor = db.cursor()
cursor.execute('select * from users')
rows = cursor.fetchall()
cursor.close()
db.close()                      # return the connection to the pool
```

### PersistentDB – thread-affinity connections

```python
from dbutils.persistent_db import PersistentDB

persist = PersistentDB(pgdb, maxusage=1000, database='mydb')
db = persist.connection()   # the same thread always gets the same connection
cursor = db.cursor()
cursor.execute('select * from users')
cursor.close()
db.close()                  # silently ignored (closeable=False by default)
```

### SteadyDB – hardened connections

```python
from dbutils.steady_db import connect

db = connect(pgdb, 10000, ['set datestyle to german'],
             host='localhost', database='mydb')
cursor = db.cursor()
cursor.execute('select * from users')
cursor.close()
db.close()                  # reopened transparently on the next use
```

### SimplePooledDB – lightweight pooling

```python
from dbutils.simple_pooled_db import PooledDB

dbpool = PooledDB(pgdb, 5, host='localhost', database='mydb')
db = dbpool.connection()    # blocks when all 5 connections are in use
cursor = db.cursor()
cursor.execute('select * from users')
cursor.close()
db.close()                  # automatically returned to the pool
```

### PostgreSQL specific modules

```python
from dbutils.persistent_pg import PersistentPg
from dbutils.pooled_pg import PooledPg
from dbutils.steady_pg import SteadyPgConnection
from dbutils.simple_pooled_pg import PooledPg as SimplePooledPg

db = SteadyPgConnection(10, ['set timezone to UTC'], dbname='mydb')
print(db.query('select current_database()'))
db.close()
```

### Advanced pools

```python
from dbutils.dynamic_pooled_db import DynamicPooledDB
from dbutils.health_check_pooled_db import HealthCheckPooledDB
from dbutils.resource_allocation_pooled_db import ResourceAllocationPooledDB
from dbutils.performance_optimized_pooled_db import PerformanceOptimizedPooledDB

pool = DynamicPooledDB(pgdb, mincached=5, maxcached=20)
pool.dynamic_expand()       # grow under high load
pool.dynamic_shrink()       # shrink under low load
pool.auto_cleanup()         # clean up surplus idle connections

health = HealthCheckPooledDB(pgdb, 5, health_check_interval=60)
health.health_check()
print(health.health_report())

fair = ResourceAllocationPooledDB(pgdb, 5, allocation_strategy='fair')
fair.set_allocation_strategy('efficient')

fast = PerformanceOptimizedPooledDB(pgdb, 5, performance_optimization=True)
print(fast.performance_report())
```

## Error handling

```python
from dbutils.pooled_db import (
    PooledDBError, NotSupportedError,
    InvalidConnectionError, TooManyConnectionsError)
from dbutils.persistent_db import PersistentDBError
from dbutils.steady_db import SteadyDBError
```

* `NotSupportedError` – the database module is not thread-safe.
* `TooManyConnectionsError` – the connection limit was exceeded
  (with `blocking=False`).
* `InvalidConnectionError` – an already closed pooled connection was used.
* The `failures` parameter configures which exceptions trigger the
  automatic failover/reconnect mechanism.

## Examples

See the `examples/` directory for complete, runnable examples covering
basic usage, advanced configuration, error handling and performance
optimization.

## Documentation

See `docs/main.rst` (English) and `docs/main.de.rst` (German) for the full
documentation, and `docs/changelog.rst` for the change history.

## Testing

```sh
pytest tests
```

## License

MIT license – see the `LICENSE` file.
