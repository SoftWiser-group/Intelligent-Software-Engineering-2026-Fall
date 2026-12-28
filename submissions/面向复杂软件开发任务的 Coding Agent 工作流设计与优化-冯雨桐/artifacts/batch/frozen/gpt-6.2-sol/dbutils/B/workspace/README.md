# DBUtils

DBUtils manages database connections in threaded Python applications. It works
with DB-API 2.0 drivers and offers adapters for both PyGreSQL interfaces.

## Install

```sh
python -m pip install .
python -m pip install '.[postgresql]'
```

The core package supports Python 3.7 through 3.13 and has no runtime
dependencies. Install the `postgresql` extra to use the PyGreSQL adapters.

## Choose a connection manager

| Manager | Behavior |
| --- | --- |
| `PooledDB` | Cache idle connections, cap physical connections, and optionally wait for or share a connection. |
| `PersistentDB` | Keep one steady connection per thread. |
| `SteadyDBConnection` | Prepare each physical session and reconnect on configured failures or usage limits. |
| `SimplePooledDB` | Cache raw connections and preserve their state on return. |

Use a dedicated lease for transactions. Hold the lease until its cursors are
finished. A pool lease context returns the connection on exit. Commit writes
explicitly in that context.

```python
import sqlite3
from dbutils import PooledDB

pool = PooledDB(
    sqlite3,
    mincached=1,
    maxcached=2,
    maxconnections=4,
    blocking=True,
    database=':memory:',
    check_same_thread=False,
)
with pool.dedicated_connection() as connection:
    with connection.cursor() as cursor:
        value = cursor.execute('SELECT 42').fetchone()[0]
    assert value == 42
pool.close()
```

For a thread-local connection, create `PersistentDB(driver, **connect_kwargs)`
and call `connection()` in each worker. Its `close()` is ignored by default.
For a single resilient wrapper, call `dbutils.connect(driver, **connect_kwargs)`.
Call `begin()` before a transaction whose statements must never be replayed.
You can also use the steady connection itself as a context manager to commit
on success and roll back on error.

The optional PostgreSQL adapters are `PersistentPg`, `PooledPg`,
`SteadyPgConnection`, and `SimplePooledPg`. They use the classic `pg` API by
default. Pass `dbapi=True` to select `pgdb` and use DB-API cursors.

## Pool extensions

- `DynamicPooledDB` adjusts idle retention to checkout demand within its
  configured limits. Call `dynamic_expand()`, `dynamic_shrink()`, or
  `dynamic_adjust_config()` to change those limits.
- `HealthCheckPooledDB` probes idle connections at configured intervals and
  discards failed ones. The worker stops when `close()` runs. Use
  `health_report()` and `auto_cleanup_invalid()` for on-demand checks.
- `ResourceAllocationPooledDB` supports ordered waiting by priority and
  arrival, reuse of recently returned connections, and adaptive reuse when
  requests compete for capacity.
- `PerformanceOptimizedPooledDB` reports checkout and release times and
  supports a bounded wait when `blocking=True`. Its `release_timeout`
  records releases that exceed the configured duration.

Run the examples after installation with `python examples/quickstart.py` and
`python examples/pool_tuning.py`. Both use SQLite. The detailed guide covers
limit semantics, retry configuration, and PostgreSQL usage. See [docs/main.rst](docs/main.rst).
