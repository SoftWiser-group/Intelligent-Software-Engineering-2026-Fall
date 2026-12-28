====================
 DBUtils für Python
====================

DBUtils ist eine Bibliothek zur Verwaltung von Datenbankverbindungen in
multithreaded Python-Anwendungen.  Sie bietet gepoolte, persistente und
"steady" Verbindungen für DB-API-2-kompatible Datenbankmodule.

Die generischen Klassen sind ``PooledDB``, ``PersistentDB``,
``SteadyDBConnection`` und ``SimplePooledDB``.  Für PyGreSQL stehen
``PooledPg``, ``PersistentPg``, ``SteadyPgConnection`` und
``SimplePooledPg`` zur Verfügung.

Beispiel
========

.. code-block:: python

    import pgdb
    from dbutils.pooled_db import PooledDB

    pool = PooledDB(pgdb, mincached=5, maxcached=20,
                    maxconnections=50, blocking=True)
    db = pool.connection()
    try:
        db.cursor().execute("SELECT * FROM users")
    finally:
        db.close()
