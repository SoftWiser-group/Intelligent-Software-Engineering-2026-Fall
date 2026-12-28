"""Handle pool exhaustion and driver compatibility errors."""

import pgdb

from dbutils.pooled_db import (
    InvalidConnectionError,
    NotSupportedError,
    PooledDB,
    TooManyConnectionsError,
)


def main():
    try:
        pool = PooledDB(
            creator=pgdb,
            maxconnections=5,
            blocking=False,
            database="mydb",
            user="user",
            password="secret",
        )
    except NotSupportedError as exc:
        print("This driver cannot be pooled safely:", exc)
        return

    try:
        db = pool.connection()
        cursor = db.cursor()
        cursor.execute("SELECT 1")
        print(cursor.fetchone())
        cursor.close()
        db.close()
    except TooManyConnectionsError:
        print("All connections are busy; retry later")
    except InvalidConnectionError as exc:
        print("Connection recovery failed:", exc)


if __name__ == "__main__":
    main()
