schedule
========

An in-process scheduler for periodic jobs with a human-friendly syntax.

.. code-block:: python

    import time
    import schedule

    def job(message="stuff"):
        print("I'm working on:", message)

    schedule.every(10).minutes.do(job)
    schedule.every().hour.do(job, message="things")
    schedule.every().day.at("10:30").do(job)
    schedule.every(5).to(10).minutes.do(job)
    schedule.every().monday.at("09:00", "Europe/Berlin").do(job)

    while True:
        schedule.run_pending()
        time.sleep(1)

Features
--------

* Units: seconds, minutes, hours, days, weeks, and weekdays.
* Specific times with ``.at()``, optionally in a time zone (via ``pytz``).
* Random intervals with ``.to()``.
* Tags, ``get_jobs``, ``clear``, ``cancel_job`` and ``CancelJob``.
* Deadlines with ``.until()``.
* The ``@repeat`` decorator.
* ``next_run()`` and ``idle_seconds()`` for status tracking.

Installation
------------

.. code-block:: bash

    pip install .
