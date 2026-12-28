DBUtils - Datenbankverbindungen fuer Multithreading-Umgebungen
==============================================================

:Version: 3.1.0
:Lizenz: MIT

DBUtils ist eine Sammlung von Python-Modulen, die es ermoeglichen,
DB-API-2-Datenbankverbindungen in Multithreading-Umgebungen wiederzuverwenden.

Module
------

* ``dbutils.steady_db`` - gehaertete Verbindungen mit automatischem
  Reconnect bei Verbindungsverlust.
* ``dbutils.persistent_db`` - persistente, thread-gebundene Verbindungen.
* ``dbutils.pooled_db`` - ein Connection-Pool mit Sharing, Caching und
  Blockierungsstrategien.
* ``dbutils.simple_pooled_db`` - ein einfacher, transparenter Pool.
* ``dbutils.steady_pg``, ``dbutils.persistent_pg``, ``dbutils.pooled_pg``,
  ``dbutils.simple_pooled_pg`` - Varianten fuer das klassische
  PyGreSQL-Modul (PostgreSQL).

Kurzes Beispiel
---------------

::

    import pgdb
    from dbutils.pooled_db import PooledDB

    pool = PooledDB(pgdb, 5, database='mydb')
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute('select * from users')
    result = cursor.fetchall()
    cursor.close()
    db.close()  # Verbindung zurueck in den Pool

Die ausfuehrliche Dokumentation findet sich in ``main.rst``.
