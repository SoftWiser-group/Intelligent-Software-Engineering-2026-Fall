# DBUtils

DBUtils manages database connections in multithreaded Python applications. It supports DB-API 2 drivers and the classic PyGreSQL interface. The base package has no runtime dependencies.

```sh
python -m pip install .
python -m pip install '.[postgresql]'  # optional PyGreSQL support
```

The package supports Python 3.7 through 3.13. For Python 3.7 and 3.8, build the universal wheel on a newer interpreter with setuptools 77 or later and install that wheel on the older interpreter.

| API | Use it when |
| --- | --- |
| `PooledDB` | Several threads need to borrow connections from a bounded pool. |
| `PersistentDB` | Each thread should keep its own connection across requests. |
| `SteadyDBConnection` or `connect()` | An individual connection needs usage limits and automatic recovery. |
| `SimplePooledDB` | A lightweight idle cache is sufficient. |
| `PooledPg`, `PersistentPg`, `SteadyPgConnection`, `SimplePooledPg` | The application uses PyGreSQL. |

## Borrow a connection

This example uses the standard library SQLite driver and a temporary disk database. It passes `check_same_thread=False` so the pool can reuse idle connections across threads. Run it from the project root with `python -m examples.pooled_sqlite`.

```python
import sqlite3
from contextlib import closing

from dbutils import PooledDB, TooManyConnectionsError

pool = PooledDB(
    sqlite3,
    maxcached=4,
    maxconnections=8,
    blocking=True,
    database="app.sqlite",
    check_same_thread=False,
    timeout=5,  # SQLite's database-lock timeout
)
try:
    with pool.dedicated_connection(timeout=2) as db:  # Pool wait timeout
        db.begin()
        with closing(db.cursor()) as cursor:
            cursor.execute("CREATE TABLE IF NOT EXISTS events (name TEXT)")
            cursor.execute("INSERT INTO events VALUES (?)", ("started",))
        db.commit()
except TooManyConnectionsError as error:
    print(error)
finally:
    pool.close()
```

A pool lease returns its connection on `close()` or context exit. Commit work explicitly. The pool rolls back pending work on return by default. `reset=False` still rolls back transactions started through `begin()` and transactions the driver reports as active. `pool.close()` drains the idle cache and retires outstanding leases as their callers return them. Subsequent calls can populate the pool again.

`mincached` controls how many connections open at startup. `maxcached` caps idle connections and `maxconnections` caps all connections. Use `0` for an unlimited cap. `maxshared` enables shared leases only with a driver that reports `threadsafety >= 2`. Use a dedicated lease for work that needs a transaction or private session state. A shared connection can serve multiple callers and a usage-driven replacement can affect results on other cursors. Close cursors before returning the connection to its pool.

## Persistent and steady connections

```python
import sqlite3

from dbutils import PersistentDB, connect

persist = PersistentDB(sqlite3, maxusage=500, database=":memory:")
try:
    db = persist.connection()
    assert db is persist.connection()
    with db as transaction, transaction.cursor() as cursor:
        print(cursor.execute("SELECT 1").fetchone())
finally:
    persist.close()  # Release this thread's cached connection

steady = connect(sqlite3, database=":memory:", maxusage=2)
try:
    with steady.cursor() as cursor:
        for number in range(4):
            print(cursor.execute("SELECT ?", (number,)).fetchone())
finally:
    steady.close()
```

Steady connections rerun the SQL in `setsession` each time they open a physical connection. `maxusage` limits successful cursor executions per physical connection. The pool and persistent manager use steady connections and support `failures` and `ping`. The `ping` mask uses `1` for checkout, `2` for cursor creation, and `4` for execution when the driver exposes a ping method. Combine the bits or use `0` to disable pinging. Set `failures` to an exception class or tuple if your driver uses a different set of disconnect errors.

Call `begin()` before executing a transaction to suspend retries and physical replacement until commit or rollback. The steady connection context manager begins a transaction and commits on success or rolls back on failure. Close the connection separately when finished. A connection loss during a transaction goes back to the caller so the application can decide whether the whole transaction is safe to retry.

## PyGreSQL and lightweight pools

Use `PooledDB(pgdb, database="mydb")` for PyGreSQL's DB-API interface. Use `PooledPg(dbname="mydb")` for the classic interface and call `db.query(...)` on the borrowed connection. The four PostgreSQL-specific APIs also accept `creator=pgdb` for DB-API mode. Additional arguments go to the driver.

`SimplePooledDB(sqlite3, 4, database="app.sqlite", check_same_thread=False)` caches four idle connections and opens extras on demand. `getConnection()` aliases `connection()`. The simple pool preserves driver state when it returns a connection to the cache. Close cursors and finish transactions before returning leases.

## Pool extensions

- `DynamicPooledDB` grows a finite idle cache as demand rises. After `idle_timeout` seconds of inactivity, the next checkout trims the idle cache and reduces its capacity. Use `dynamic_shrink()`, `auto_cleanup()` or `dynamic_adjust_config()` to resize it explicitly.
- `HealthCheckPooledDB` checks idle connections periodically and discards unhealthy ones. `health_report()` reports live idle counts. `health_check_interval=0` selects manual checks. For background checks, use connections that can move across threads.
- `ResourceAllocationPooledDB` can order blocking requests by priority and arrival time. It also offers a policy that reuses the most recently returned connection.
- `PerformanceOptimizedPooledDB` records average acquisition and release times. Its optional tuning moves dedicated connection work outside the main pool lock and allows acquisition wait and reset-duration limits. A slow synchronous reset completes before the pool discards the connection.

Run `python -m examples.pool_tuning` for a performance configuration and `python -m pytest` for the test suite. The extended guide and a German introduction are available in the `docs` directory.
