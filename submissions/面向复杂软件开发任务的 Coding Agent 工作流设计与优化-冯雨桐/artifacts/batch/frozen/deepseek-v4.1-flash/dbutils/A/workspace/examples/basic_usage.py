"""Basic PooledDB usage."""

import pgdb

from dbutils.pooled_db import PooledDB


def main():
    pool = PooledDB(
        creator=pgdb,
        mincached=2,
        maxcached=10,
        maxconnections=20,
        database="mydb",
        user="user",
        password="secret",
    )

    db = pool.connection()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT current_database(), current_user")
        print(cursor.fetchone())
        cursor.close()
    finally:
        db.close()


if __name__ == "__main__":
    main()
