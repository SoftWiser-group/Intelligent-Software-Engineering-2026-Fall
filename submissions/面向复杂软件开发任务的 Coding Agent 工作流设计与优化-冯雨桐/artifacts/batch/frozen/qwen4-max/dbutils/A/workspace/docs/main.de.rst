DBUtils Benutzerhandbuch
========================

:Version: 3.1.0
:Lizenz: MIT

Zusammenfassung
---------------

DBUtils ist eine Sammlung von Python-Modulen, die **stabile, persistente
und gepoolte Datenbankverbindungen für Multithreading-Umgebungen**
bereitstellen.  DBUtils funktioniert mit jedem DB-API-2-konformen
Datenbankmodul und bietet spezielle Unterstützung für PostgreSQL über
PyGreSQL.

Die Module
----------

* ``steady_db``: gehärtete Verbindungen mit automatischem Reconnect
* ``persistent_db``: thread-gebundene persistente Verbindungen
* ``pooled_db``: ein Connection-Pool mit allen Funktionen
* ``simple_pooled_db``: ein einfacher Connection-Pool
* ``steady_pg``, ``persistent_pg``, ``pooled_pg``, ``simple_pooled_pg``:
  dieselben Funktionen für PostgreSQL (PyGreSQL)
* ``dynamic_pooled_db``, ``health_check_pooled_db``,
  ``resource_allocation_pooled_db``, ``performance_optimized_pooled_db``:
  erweiterte Pools mit dynamischer Skalierung, Gesundheitsprüfung,
  Zuteilungsstrategien und Performance-Optimierung

Verwendung
----------

Connection-Pool::

    from dbutils.pooled_db import PooledDB

    pool = PooledDB(pgdb, 5, database='meinedb')
    db = pool.connection()
    cursor = db.cursor()
    cursor.execute('select * from users')
    cursor.close()
    db.close()  # Verbindung zurück in den Pool

Persistente Verbindungen::

    from dbutils.persistent_db import PersistentDB

    persist = PersistentDB(pgdb, 1000, database='meinedb')
    db = persist.connection()  # derselbe Thread nutzt dieselbe Verbindung

Gehärtete Verbindungen::

    from dbutils.steady_db import connect

    db = connect(pgdb, 10000, ['set datestyle to german'],
                 host='localhost', database='meinedb')

Die vollständige Dokumentation finden Sie in ``main.rst`` (englisch).

Installation
------------

::

    pip install .
    pip install ".[pg]"   # mit PyGreSQL für PostgreSQL

Voraussetzungen: Python >= 3.7, <= 3.13.
