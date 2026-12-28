# DBUtils

DBUtils manages database connections for threaded Python programs. Choose a pool when workers borrow connections for individual requests. Choose a persistent connection when a worker needs the same database session across requests.

| Manager | What `connection()` gives you | What `close()` does on the connection |
| --- | --- | --- |
| `PooledDB` | A lease on a stable connection | Returns the lease and resets the session with a rollback on final return |
| `PersistentDB` | The calling thread’s stable connection | Keeps the session open by default |
| `SteadyDB` / `connect()` | A stable connection, constructed directly | Closes the handle and allows a later cursor to reopen it |
| `SimplePooledDB` | A lease on a driver connection | Returns the handle with its driver state intact |

## Install

```sh
python -m pip install .
```

The core uses the standard library and supports Python 3.7 through 3.13. Building from source uses setuptools 77 or newer. Install `.[postgres]` for PyGreSQL, `.[docs]` to regenerate the manual, or `.[dev]` for development tools.

## Borrow a connection

```python
import sqlite3
from dbutils import PooledDB

with PooledDB(sqlite3, mincached=1, maxcached=2, maxconnections=4,
              blocking=True, database=':memory:', check_same_thread=False) as pool:
    with pool.dedicated_connection() as db, db.cursor() as cur:
        cur.execute('SELECT ? + ?', (20, 22))
        print(cur.fetchone()[0])  # 42
```

A pooled context returns the lease on exit. For writes, acquire a dedicated lease, call `begin()` before the first statement and `commit()` when the unit of work succeeds. On return, the default reset rolls back outstanding work. A context on a standalone steady or persistent connection begins a transaction and commits or rolls it back on exit.

## Configure for the workload

- `mincached` warms the pool at startup. `maxcached` caps idle handles and `maxconnections` caps physical connections. A zero upper limit means unlimited.
- `maxshared` permits sharing only when the driver has DB-API thread safety level 2 or higher. Use shared leases for independent reads in autocommit mode. Dedicated leases isolate transactions and session state.
- `blocking=True` waits for capacity. The default raises `TooManyConnectionsError` immediately. Closing the pool wakes waiters and closes outstanding handles as they return.
- `maxusage` rotates a connection after the configured number of successful calls to execute, executemany or callproc. `setsession` runs on every new handle. Explicit transactions defer rotation and automatic replay.
- `failures` selects exceptions that permit one reconnect and retry. Configure it narrowly for your driver. After a lost response, the server may already have executed a statement. Use explicit transactions for writes and handle an uncertain commit outcome at the application level.
- `ping` is a bit mask. Values 1, 2 and 4 enable driver pings on checkout, cursor creation and execution respectively. Combine them as 7 for all three. A value of 0 disables proactive driver pings.

## PostgreSQL

Use `PooledDB(pgdb, ...)` with a DB-API driver. `SteadyPgConnection`, `PersistentPg`, `PooledPg` and `SimplePooledPg` default to classic `pg.DB`. They accept `creator=pgdb` for DB-API access. Arguments such as `dbname`, `database`, `host` and driver timeouts pass through to the selected driver. PyGreSQL loads when a classic connection manager needs it.

## Run the examples

```sh
python -m examples.sqlite_demo
python -m examples.pool_policies
python -m examples.postgres my_database
```

The first two examples run locally with SQLite. The last uses a PostgreSQL database and the connection credentials configured for PyGreSQL. Policy examples cover dynamic cache sizing, idle health checks, priority allocation and latency reporting. [Connection management guide](docs/main.rst) · [HTML manual](docs/main.html)

## Verify the project

```sh
python -m pip install '.[test]'
python -m pytest
```
