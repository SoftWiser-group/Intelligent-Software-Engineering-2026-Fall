# DBUtils

DBUtils is a Python library for robust database connection management in
multi-threaded applications.  It provides:

* **pooled connections** with optional sharing and a hard upper limit,
* **persistent, thread-affine connections**,
* **hardened connections** that transparently reconnect after a database
  restart or after a configurable number of uses,
* a **simple transparent pool**, and
* dedicated helpers for the classic **PyGreSQL** API.

DBUtils works with DB-API 2 compatible drivers such as `pgdb`, `psycopg2`,
`sqlite3`, and many others.  PyGreSQL is an optional dependency used by the
`*_pg` modules.

## Installation

```console
pip install DBUtils
```

To install the optional PostgreSQL drivers and development tools:

```console
pip install "DBUtils[pg,docs,test]"
```

DBUtils requires Python 3.7 through 3.13.

## Quick start: PooledDB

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
    database="mydb",
    user="user",
    password="secret",
)

db = pool.connection()
try:
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users")
    for row in cursor.fetchall():
        print(row)
    cursor.close()
finally:
    db.close()  # returns the connection to the pool
```

Use `pool.dedicated_connection()` when a connection must not be shared with
other callers.

## PersistentDB

A `PersistentDB` keeps one connection per thread.  The connection is created
lazily on first use and reused by that thread.  With `closeable=False`
(the default) `close()` is intentionally ignored and the connection remains
available for the thread.

```python
import pgdb
from dbutils.persistent_db import PersistentDB

persist = PersistentDB(
    creator=pgdb,
    maxusage=5000,
    setsession=["set timezone to UTC"],
    ping=2,
    closeable=False,
    database="mydb",
)

db = persist.connection()
cursor = db.cursor()
cursor.execute("SELECT * FROM users")
row = cursor.fetchone()
cursor.close()

try:
    db.begin()
    cursor = db.cursor()
    cursor.execute("INSERT INTO users VALUES (?, ?)", ("John", "Doe"))
    db.commit()
except Exception:
    db.rollback()
    raise
```

## SteadyDB

`steady_db.connect()` hardens an individual connection.  If the database is
restarted, or if `maxusage` is exceeded, the next operation reopens the
connection.  Session commands are applied again after each reconnect.

```python
import pgdb
from dbutils.steady_db import connect

db = connect(
    pgdb,
    maxusage=10000,
    setsession=["set datestyle to german"],
    closeable=True,
    host="localhost",
    database="mydb",
)

cursor = db.cursor()
cursor.execute("SELECT * FROM users")
result = cursor.fetchall()
cursor.close()
db.close()
```

Connections support the context manager protocol.  Leaving the block commits
the transaction, or rolls it back when an exception is raised:

```python
with connect(pgdb, database="mydb") as db:
    db.cursor().execute("UPDATE counters SET value = value + 1")
```

## SimplePooledDB

The simple pool is a small, completely transparent pool.  Calling `close()`
on the proxy returns the underlying connection to the cache immediately.

```python
import pgdb
from dbutils.simple_pooled_db import PooledDB

pool = PooledDB(pgdb, 5, host="localhost", database="mydb", user="user")
db = pool.connection()          # same as pool.getConnection()
cursor = db.cursor()
cursor.execute("SELECT * FROM users")
print(cursor.fetchall())
cursor.close()
db.close()                      # returned to the pool
```

## PostgreSQL helpers

The `dbutils.*_pg` modules use the classic PyGreSQL `pg` connection API
(`pg.connect`, `query()`, `begin()`, `end()`, `get_tables()`, and so on):

```python
from dbutils.persistent_pg import PersistentPg
from dbutils.pooled_pg import PooledPg
from dbutils.steady_pg import SteadyPgConnection

steady = SteadyPgConnection(maxusage=100, dbname="mydb")
print(steady.query("select version()"))
steady.close()

persist = PersistentPg(maxusage=5000, dbname="mydb")
db = persist.connection()

pool = PooledPg(mincached=2, maxcached=10, maxconnections=20, dbname="mydb")
pgdb_con = pool.connection()
print(pgdb_con.query("select 1"))
pgdb_con.close()
```

The DB-API 2 PostgreSQL interface can be used with the generic classes by
passing `pgdb` as the creator.

## Configuration notes

### PooledDB

| Parameter | Meaning |
| --- | --- |
| `mincached` | Number of idle connections created at startup. |
| `maxcached` | Maximum number of idle connections; `0` means unlimited. |
| `maxshared` | Maximum number of shared connections; `0` disables sharing. |
| `maxconnections` | Maximum total connections; `0` means unlimited. |
| `blocking` | Wait for a connection instead of raising when the limit is hit. |
| `maxusage` | Number of uses before a connection is reopened; `0` is unlimited. |
| `setsession` | SQL commands executed when a connection is created. |
| `reset` | Roll back a connection when it is returned to the pool. |
| `failures` | Exception class or tuple identifying failed connections. |
| `ping` | Bit mask: `1` on request, `2` on cursor creation, `4` on execute. |

For a web application, a typical production configuration is:

```python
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
    database="mydb",
)
```

### PersistentDB

```python
persist = PersistentDB(
    creator=pgdb,
    maxusage=5000,
    setsession=["set timezone to UTC"],
    ping=2,
    closeable=False,
    database="mydb",
)
```

## Error handling

```python
from dbutils.pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    PooledDBError,
    TooManyConnectionsError,
)

try:
    db = pool.connection()
except TooManyConnectionsError:
    # All connections are busy and blocking=False.
    ...
except InvalidConnectionError:
    # A cached connection could not be used.
    ...
except NotSupportedError:
    # The creator is not a thread-safe DB-API 2 module.
    ...
```

Exception hierarchy:

```text
Exception
├── PooledDBError
│   ├── InvalidConnectionError
│   ├── NotSupportedError
│   └── TooManyConnectionsError
├── PersistentDBError
└── SteadyDBError
    └── InvalidConnectionError
```

`InvalidConnectionError` exported from `dbutils.pooled_db` derives from both
`PooledDBError` and the steady-connection error for backward compatibility.

## Monitoring and tuning

Steady connections expose useful state:

```python
db = connect(pgdb, maxusage=100, database="mydb")
assert db._usage == 0
cursor = db.cursor()
cursor.execute("select 1")
assert db._con.num_queries == 1
assert db._con.open_cursors == 1
cursor.close()
assert db._con.open_cursors == 0
```

The pool has a `cache` property and exposes `_idle_cache` and
`_shared_cache` for diagnostics.  The optional `DynamicPooledDB`,
`HealthCheckPooledDB`, `ResourceAllocationPooledDB`, and
`PerformanceOptimizedPooledDB` classes add runtime resizing, health checks,
allocation policies, and timing reports.

## Threading

* Each `PersistentDB` instance uses a `threading.local` object, so each
  thread receives its own connection.
* `PooledDB` is protected by a condition variable and is safe to share
  between threads.
* Shared connections require a driver with an appropriate `threadsafety`
  level.  A module whose `threadsafety` is `0` is rejected with
  `NotSupportedError`.
* The simple pool protects its cache with a lock; cursors and connections
  still follow the thread-safety rules of the underlying driver.

## License

DBUtils is distributed under the MIT license.  See `LICENSE`.
