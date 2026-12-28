"""Run with python -m examples.postgres DBNAME using local PostgreSQL credentials."""
import argparse

from dbutils import PersistentPg, PooledPg, SimplePooledPg, SteadyPgConnection


def main(dbname):
    import pgdb

    con = SteadyPgConnection(maxusage=1000, setsession=["SET TIME ZONE 'UTC'"], dbname=dbname)
    try:
        with con:
            print(con.query('SELECT current_database()').getresult())
    finally:
        con.close()

    store = PersistentPg(closeable=True, dbname=dbname)
    con = store.connection()
    try:
        print(con.get_tables())
    finally:
        con.close()

    simple = SimplePooledPg(2, dbname=dbname)
    try:
        with simple.connection() as lease:
            print(lease.query('SELECT current_user').getresult())
    finally:
        simple.close()

    with PooledPg(creator=pgdb, mincached=1, maxcached=4, maxconnections=8,
                  database=dbname) as pool:
        with pool.dedicated_connection() as lease, lease.cursor() as cur:
            cur.execute('SELECT current_date')
            print(cur.fetchone())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dbname')
    main(parser.parse_args().dbname)
