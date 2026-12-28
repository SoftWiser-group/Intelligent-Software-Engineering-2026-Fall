DBUtils Dokumentation
=====================

DBUtils stellt stabile, persistente und gepoolte Datenbankverbindungen fuer
multithreaded Python-Anwendungen bereit.  Die Bibliothek unterstuetzt
DB-API-2-Treiber und enthaelt spezielle Klassen fuer die klassische
PyGreSQL-Schnittstelle.

Installation
------------

::

    pip install .

Fuer PostgreSQL und Entwicklerwerkzeuge::

    pip install ".[pg,docs,test]"

Verbindungspool
---------------

``PooledDB`` verwaltet einen Cache von Leerlaufverbindungen.  Jede
Verbindung wird durch ``SteadyDBConnection`` abgesichert und nach einem
Verbindungsverlust automatisch neu geoeffnet.

::

    import pgdb
    from dbutils.pooled_db import PooledDB

    pool = PooledDB(
        creator=pgdb,
        mincached=5,
        maxcached=20,
        maxshared=10,
        maxconnections=50,
        blocking=True,
        maxusage=1000,
        setsession=["set datestyle to german"],
        database="mydb",
        user="user",
        password="secret",
    )

    db = pool.connection()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users")
        rows = cursor.fetchall()
        cursor.close()
    finally:
        db.close()

Persistente Verbindungen
------------------------

``PersistentDB`` legt pro Thread genau eine Verbindung in einem
``threading.local``-Objekt ab.  Derselbe Thread erhaelt bei jedem Aufruf
dieselbe Verbindung.

::

    import pgdb
    from dbutils.persistent_db import PersistentDB

    persist = PersistentDB(
        creator=pgdb,
        maxusage=5000,
        setsession=["set timezone to UTC"],
        ping=2,
        closeable=False,
        database="mydb",
    )
    db = persist.connection()

Robuste Einzelverbindungen
--------------------------

``steady_db.connect()`` erstellt eine abgesicherte Verbindung mit
automatischer Wiederverbindung, Sitzungsbefehlen, Nutzungslimit und
Kontextmanager-Unterstuetzung.

::

    import pgdb
    from dbutils.steady_db import connect

    db = connect(pgdb, maxusage=10000, database="mydb")
    with db:
        db.cursor().execute("UPDATE counters SET value = value + 1")

Einfacher Pool
--------------

``simple_pooled_db.PooledDB`` ist ein kleiner transparenter Pool.  Ein
Aufruf von ``close()`` gibt die Verbindung sofort an den Cache zurueck.

PostgreSQL
----------

Die Module ``persistent_pg``, ``pooled_pg``, ``steady_pg`` und
``simple_pooled_pg`` verwenden die klassische PyGreSQL-API::

    from dbutils.steady_pg import SteadyPgConnection

    db = SteadyPgConnection(maxusage=100, dbname="mydb")
    result = db.query("select version()")
    db.begin()
    db.query("update counters set value = value + 1")
    db.commit()
    db.close()

Fehlerbehandlung
----------------

``PooledDBError`` ist die Basisklasse fuer Poolfehler.  Die Unterklassen
sind ``NotSupportedError``, ``TooManyConnectionsError`` und
``InvalidConnectionError``.  Fuer persistente und abgesicherte
Einzelverbindungen stehen ``PersistentDBError`` und ``SteadyDBError`` zur
Verfuegung.

Weitere Poolvarianten
---------------------

``DynamicPooledDB`` ermoeglicht dynamische Groessenanpassung,
``HealthCheckPooledDB`` prueft Verbindungen, ``ResourceAllocationPooledDB``
steuert Zuteilungsstrategien und ``PerformanceOptimizedPooledDB`` sammelt
Zeitmesswerte.

Lizenz
------

MIT.  Siehe ``LICENSE``.
