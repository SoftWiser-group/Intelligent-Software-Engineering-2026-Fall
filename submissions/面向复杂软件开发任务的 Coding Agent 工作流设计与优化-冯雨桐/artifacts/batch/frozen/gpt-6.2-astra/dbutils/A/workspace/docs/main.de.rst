Datenbankverbindungen mit DBUtils
=================================

Verbindungen ausleihen
----------------------

PooledDB verwaltet gemeinsam genutzte und exklusive Verbindungen. mincached legt die Anzahl der beim Start geöffneten Verbindungen fest. maxconnections begrenzt die Zahl der physischen Verbindungen. Bei blocking=True wartet ein Thread, bis eine Verbindung verfügbar ist. Ohne Wartebetrieb löst der Pool TooManyConnectionsError aus.

::

    import sqlite3
    from dbutils import PooledDB

    with PooledDB(sqlite3, database=':memory:') as pool:
        with pool.dedicated_connection() as db, db.cursor() as cur:
            cur.execute('select 42')
            print(cur.fetchone())

Transaktionen
-------------

Eine exklusive Verbindung eignet sich für Transaktionen. begin() schützt den laufenden Vorgang vor automatischer Wiederholung und vor einem Verbindungswechsel durch maxusage. commit() bestätigt die Änderungen. rollback() verwirft sie. Beim Verlassen des Pool-Kontexts einer ausgeliehenen Verbindung wird diese zurückgegeben.

Persistente Verbindungen
------------------------

PersistentDB liefert innerhalb eines Threads dieselbe Verbindung. Mit setsession lassen sich SQL-Anweisungen für die Initialisierung jeder neuen physischen Verbindung hinterlegen. Die Option closeable=True erlaubt das ausdrückliche Schließen. Eine spätere Abfrage kann die Verbindung wieder öffnen.

.. image:: persistent.png
   :alt: Jeder Thread verwendet eine eigene persistente Verbindung.

PostgreSQL und Diagnose
-----------------------

PooledPg, PersistentPg und SteadyPgConnection unterstützen die klassische PyGreSQL-Schnittstelle. Für DB-API-Anwendungen kann auch pgdb als creator übergeben werden. HealthCheckPooledDB prüft freie Verbindungen im Hintergrund. PerformanceOptimizedPooledDB misst die mittlere Zeit für Ausleihe und Rückgabe. Ausführbare Beispiele befinden sich im Verzeichnis examples.
