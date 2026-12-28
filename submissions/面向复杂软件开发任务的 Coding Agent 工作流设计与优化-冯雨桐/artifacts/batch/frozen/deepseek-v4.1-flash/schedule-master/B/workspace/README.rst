schedule
========

A simple, lightweight, in-process task scheduler with a human-friendly API.
``schedule`` lets Python callables run periodically without spawning extra
threads or processes.

Quick start
-----------

.. code-block:: python

    import time
    import schedule


    def job():
        print("Hello, world!")


    schedule.every(10).minutes.do(job)
    schedule.every().hour.do(job)
    schedule.every().day.at("10:30").do(job)
    schedule.every().monday.do(job)
    schedule.every().wednesday.at("13:15").do(job)

    while True:
        schedule.run_pending()
        time.sleep(1)

Features
--------

* Seconds, minutes, hours, days, and weeks.
* Fixed times of day and weekday-specific jobs.
* Random execution windows with ``.to()``.
* Tags, cancellation, and deadline handling.
* Decorator-based registration with ``@repeat``.
* Timezone-aware scheduling using either a ``tzinfo`` object or an IANA
  timezone name such as ``"UTC"``.

Timezone-aware jobs
-------------------

.. code-block:: python

    schedule.every().day.at("10:30", "Europe/Berlin").do(job)
    schedule.every().monday.at("09:00", "UTC").do(job)

Passing a string timezone name uses ``pytz`` when it is installed and falls
back to the standard-library ``zoneinfo`` module on Python 3.9 and newer.
Already-created ``tzinfo`` instances are also accepted.

Installation
------------

.. code-block:: console

    pip install .

The scheduler has no mandatory third-party runtime dependency.  Timezone
names use ``pytz`` when installed or ``zoneinfo`` otherwise.  Test,
documentation, and development tools are declared in ``pyproject.toml``.
