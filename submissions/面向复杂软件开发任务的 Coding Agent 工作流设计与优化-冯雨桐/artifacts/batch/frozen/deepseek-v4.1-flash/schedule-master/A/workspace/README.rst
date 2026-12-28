schedule
========

Python job scheduling for humans.

``schedule`` is a lightweight in-process task scheduler with a friendly,
builder-style API and no required runtime dependencies.

Usage
-----

.. code-block:: python

    import schedule
    import time

    def job():
        print("Working...")

    schedule.every(10).minutes.do(job)
    schedule.every().hour.do(job)
    schedule.every().day.at("10:30").do(job)

    while True:
        schedule.run_pending()
        time.sleep(1)

Features
--------

* Simple interval-based scheduling: seconds, minutes, hours, days, and weeks.
* Scheduling at specific times and on specific weekdays.
* Random execution ranges with ``.to()``.
* Job tags, cancellation, and expiration with ``.until()``.
* A ``@repeat`` decorator for concise job definitions.
* Optional timezone-aware scheduling through ``pytz``.
