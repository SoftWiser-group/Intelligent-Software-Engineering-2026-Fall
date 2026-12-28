"""Query PostgreSQL through either PyGreSQL interface."""

import argparse

from dbutils import PooledPg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database')
    parser.add_argument('--db-api', action='store_true', help='use pgdb instead of pg')
    args = parser.parse_args()
    if args.db_api:
        import pgdb

        pool = PooledPg(maxconnections=2, creator=pgdb, database=args.database)
    else:
        pool = PooledPg(maxconnections=2, dbname=args.database)
    try:
        with pool.dedicated_connection() as db:
            result = db.query('SELECT current_database()')
            if args.db_api:
                with result as cursor:
                    print(cursor.fetchone())
            else:
                print(result.getresult())
    finally:
        pool.close()


if __name__ == '__main__':
    main()
