# DBUtils

DBUtils manages DB-API connections for multithreaded applications on Python 3.7–3.13. Install the project with `python -m pip install .`. For PostgreSQL, `python -m pip install '.[postgres]'` adds PyGreSQL. The generic API also works with the standard library's `sqlite3`.

## Borrow a connection

```python
import sqlite3
from dbutils import PooledDB

pool = PooledDB(sqlite3, mincached=1, maxconnections=8, blocking=True,
                database='app.sqlite', check_same_thread=False)
try:
    with pool.dedicated_connection() as db:
        with db.cursor() as cur:
            cur.execute('SELECT 1')
            print(cur.fetchone())
finally:
    pool.close()
```

The pooled context returns the lease. Call `db.begin()` before a transaction and explicitly commit or roll back before returning the connection. By default the final return rolls back outstanding work. Use dedicated leases when transaction state must be private. `maxshared` enables sharing on drivers with DB-API thread safety of at least 2. Configure the driver to permit sequential cross-thread use when idle connections migrate between workers.

## Connection lifetimes and recovery

* `PersistentDB(creator).connection()` returns one steady handle per thread. `close()` preserves it by default. `steady_connection()` creates an independent handle.
* `connect(creator, maxusage=1000, setsession=[...])` returns a steady connection. `with db:` starts a transaction and commits on success or rolls back after an exception. Usage-limit recycling waits until the transaction ends.
* Outside explicit transactions a configured driver failure can replace the connection and retry an operation once. Session SQL runs on every replacement. Use an explicit transaction for writes whose outcome could be ambiguous after network failure. Handle errors at the transaction boundary.
* The `ping` mask selects checks at checkout (`1`), cursor creation (`2`) and execution (`4`). Combine these bits for multiple checks.
* `SimplePooledDB(creator, maxconnections)` blocks when all leases are busy and preserves driver state on return. Close cursors and finish transactions before `close()` or context exit. `getConnection()` is an alias for `connection()`.
* Use `PersistentPg`, `PooledPg`, `SteadyPg` and `SimplePooledPg` with the classic PyGreSQL `pg.DB` interface. For example, `SteadyPg(dbname='app').query('SELECT 1')` uses the classic query API. For the PostgreSQL DB-API interface, pass `pgdb` as the creator to the generic classes.

## Pool policies

Each policy accepts the `PooledDB` constructor options. `maxconnections=0` allows unlimited physical connections. A finite cap with `blocking=False` raises `TooManyConnectionsError` when capacity is exhausted.

| Pool | Configuration and behavior |
| --- | --- |
| `DynamicPooledDB` | Use `dynamic_expand()` and `dynamic_shrink()` to adjust a finite idle cache bound. `dynamic_adjust_config(mincached=2, maxcached=8)` prewarms available slots and closes surplus idle handles. `auto_cleanup()` trims to the warm floor. Active leases finish normally. |
| `HealthCheckPooledDB` | `health_check_interval=60` scans idle connections every minute. Zero enables manual checks only. `health_report()` counts valid and invalid idle handles. `health_check()` and `auto_cleanup_invalid()` discard failed handles. Subsequent checkouts can open replacements. Call `close()` to stop the monitor. |
| `ResourceAllocationPooledDB` | `allocation_strategy='fair'` grants equal-priority waiters leases in arrival order. `set_priority('high')` sets the priority for subsequent requests. `set_allocation_strategy('efficient')` favors hot cached handles. `dynamic_adjust_strategy()` switches cache reuse according to contention. |
| `PerformanceOptimizedPooledDB` | Optimization prewarms a connection, reuses recently returned handles and wakes one waiter for a dedicated slot. `performance_report()` gives cumulative checkout and return seconds and counts. `set_performance_tuning_config(acquisition_timeout=2, release_timeout=0.5)` limits blocking capacity waits and counts slow returns. Every return finishes its reset and cleanup. |

Run `python examples/transactions.py` after installation for a complete example of transaction error handling and pool timing. Run `python -m unittest discover -s tests` for the local regression suite.
