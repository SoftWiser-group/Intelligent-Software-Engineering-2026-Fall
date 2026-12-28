"""PostgreSQL specific examples for DBUtils.

Requires PyGreSQL (pip install PyGreSQL) and a running PostgreSQL
server.  Adjust the connection parameters below before running:

    python examples/postgresql_usage.py
"""

try:
    import pg  # noqa: F401
    import pgdb  # noqa: F401
except ImportError:
    raise SystemExit('This example requires PyGreSQL: pip install PyGreSQL')

from dbutils.persistent_pg import PersistentPg
from dbutils.pooled_pg import PooledPg
from dbutils.simple_pooled_pg import PooledPg as SimplePooledPg
from dbutils.steady_pg import SteadyPgConnection

PARAMS = {'dbname': 'mydb', 'user': 'myuser'}


def steady_pg_example():
    db = SteadyPgConnection(
        maxusage=10, setsession=['set timezone to UTC'],
        closeable=True, **PARAMS)
    print(db.query('select current_database()'))
    db.begin()
    db.query('select 1')
    db.commit()
    db.reopen()
    db.close()


def persistent_pg_example():
    persist = PersistentPg(1000, ['set timezone to UTC'], **PARAMS)
    db = persist.connection()
    cursor = db.cursor()
    cursor.execute('select current_database()')
    print(cursor.fetchone())
    cursor.close()
    db.close()  # ignored


def pooled_pg_example():
    pool = PooledPg(5, 20, 10, 50, blocking=True, **PARAMS)
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute('select current_database()')
    print(cursor.fetchall())
    cursor.close()
    db.close()  # return to the pool


def simple_pooled_pg_example():
    pool = SimplePooledPg(5, **PARAMS)
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute('select current_database()')
    print(cursor.fetchone())
    cursor.close()
    db.close()  # return to the pool


if __name__ == '__main__':
    steady_pg_example()
    persistent_pg_example()
    pooled_pg_example()
    simple_pooled_pg_example()
    print('All PostgreSQL examples finished successfully.')
