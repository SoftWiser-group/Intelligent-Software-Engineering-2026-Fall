DBUtils
=======

DBUtils is a suite of Python modules for managing database connections in
multi-threaded environments. It provides hardened ("steady") connections that
reopen transparently, thread-affine persistent connections, and connection
pools for any DB-API 2 compliant database module, plus variants for the
classic PyGreSQL API.

Installation:

    pip install DBUtils          # core
    pip install "DBUtils[pg]"    # with PyGreSQL

Quick start:

```python
import pgdb
from dbutils.pooled_db import PooledDB

pool = PooledDB(pgdb, mincached=5, database='mydb')
with pool.connection() as db:
    cursor = db.cursor()
    cursor.execute('select * from users')
    rows = cursor.fetchall()
    cursor.close()
```
