"""Advanced pool and persistent-connection configuration."""

import pgdb

from dbutils.persistent_db import PersistentDB
from dbutils.pooled_db import PooledDB


def create_pool():
    return PooledDB(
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


def create_persistent_generator():
    return PersistentDB(
        creator=pgdb,
        maxusage=5000,
        setsession=["set timezone to UTC"],
        ping=2,
        closeable=False,
        database="mydb",
        user="user",
        password="secret",
    )


def main():
    pool = create_pool()
    dedicated = pool.dedicated_connection()
    try:
        cursor = dedicated.cursor()
        cursor.execute("SELECT count(*) FROM users")
        print("users:", cursor.fetchone()[0])
        cursor.close()
    finally:
        dedicated.close()

    persist = create_persistent_generator()
    db = persist.connection()
    cursor = db.cursor()
    cursor.execute("SELECT current_timestamp")
    print("timestamp:", cursor.fetchone()[0])
    cursor.close()


if __name__ == "__main__":
    main()
