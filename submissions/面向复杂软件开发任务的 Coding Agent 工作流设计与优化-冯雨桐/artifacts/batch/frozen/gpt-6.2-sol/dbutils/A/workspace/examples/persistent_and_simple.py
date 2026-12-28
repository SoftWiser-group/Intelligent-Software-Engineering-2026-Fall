"""Use a thread-local connection and a lightweight connection cache."""

import sqlite3

from dbutils import PersistentDB, SimplePooledDB


def main():
    persist = PersistentDB(sqlite3, maxusage=500, database=':memory:')
    try:
        db = persist.connection()
        with db as transaction, transaction.cursor() as cursor:
            print(cursor.execute('SELECT ?', ('persistent',)).fetchone())
    finally:
        persist.close()

    pool = SimplePooledDB(sqlite3, 2, database=':memory:')
    try:
        with pool.getConnection() as db:
            cursor = db.cursor()
            try:
                print(cursor.execute('SELECT ?', ('simple pool',)).fetchone())
            finally:
                cursor.close()
    finally:
        pool.close()


if __name__ == '__main__':
    main()
