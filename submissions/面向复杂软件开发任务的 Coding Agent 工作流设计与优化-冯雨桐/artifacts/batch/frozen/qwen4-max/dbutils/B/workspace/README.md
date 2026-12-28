# DBUtils

DBUtils is a suite of Python modules allowing DB-API 2 database connections
to be reused in multi-threaded environments, providing persistent
(thread-affine) connections and connection pools.

## Modules

* `dbutils.steady_db` - hardened ("steady") DB-API 2 connections with
  automatic reconnection, usage limits and session preparation.
* `dbutils.persistent_db` - persistent, thread-affine DB-API 2 connections.
* `dbutils.pooled_db` - a full-featured DB-API 2 connection pool with
  sharing, caching, blocking and reset strategies.
* `dbutils.simple_pooled_db` - a lightweight, transparent DB-API 2 pool.
* PostgreSQL specific variants for the classic PyGreSQL `pg` API:
  `steady_pg`, `persistent_pg`, `pooled_pg`, `simple_pooled_pg`.
* Extension pools based on `PooledDB`: `dynamic_pooled_db`
  (dynamic scaling), `health_check_pooled_db` (health monitoring),
  `resource_allocation_pooled_db` (allocation strategies) and
  `performance_optimized_pooled_db` (performance tuning).

## Installation

```bash
pip install .            # core library
pip install .[pg]        # with PyGreSQL for the PostgreSQL modules
pip install .[dev]       # with development/testing tools
```

## Quick start

```python
from dbutils.pooled_db import PooledDB
import pgdb  # any DB-API 2 compliant module

pool = PooledDB(pgdb, mincached=5, maxconnections=20, blocking=True,
                database='mydb', user='user', password='pass')

db = pool.connection()          # get a connection from the pool
cursor = db.cursor()
cursor.execute('select * from users')
rows = cursor.fetchall()
cursor.close()
db.close()                      # return the connection to the pool
```

See the `docs` directory and the tests for more usage examples.
