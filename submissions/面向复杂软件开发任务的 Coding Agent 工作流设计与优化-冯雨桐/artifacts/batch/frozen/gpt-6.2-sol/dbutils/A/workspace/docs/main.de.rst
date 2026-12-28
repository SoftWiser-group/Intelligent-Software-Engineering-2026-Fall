DBUtils Benutzerhandbuch
=======================

DBUtils verwaltet Datenbankverbindungen für Python-Anwendungen mit mehreren
Threads. Das Paket lässt sich mit ``python -m pip install .`` installieren.
Für die klassische PyGreSQL-Schnittstelle gibt es das Extra ``postgresql``.

Verbindungspool und langlebige Verbindungen
------------------------------------------

``PooledDB`` leiht Verbindungen aus einem Pool aus. ``mincached`` gibt die
Anzahl der beim Start geöffneten Verbindungen an. ``maxcached`` begrenzt den
Leerlaufbestand und ``maxconnections`` die Gesamtzahl. Vor der Rückgabe muss
die Anwendung erfolgreiche Schreibvorgänge mit ``commit()`` bestätigen.

.. image:: pooled.png
   :alt: Mehrere Threads teilen sich einen Verbindungspool

``PersistentDB`` hält eine eigene Verbindung pro Thread. Der Thread kann
seine Verbindung mit ``close()`` am Verbindungsmanager freigeben.

.. image:: persistent.png
   :alt: Jeder Thread behält eine eigene Verbindung

Wiederherstellung
-----------------

Eine Steady-Verbindung kann die physische Verbindung nach einem Ausfall neu
öffnen. Nach jeder Neueröffnung führt sie die in ``setsession`` hinterlegten
SQL-Anweisungen aus. ``begin()`` verhindert eine automatische Wiederholung
während einer laufenden Transaktion. Die Anwendung entscheidet bei einem
Ausfall, ob sie die gesamte Transaktion wiederholen kann.
