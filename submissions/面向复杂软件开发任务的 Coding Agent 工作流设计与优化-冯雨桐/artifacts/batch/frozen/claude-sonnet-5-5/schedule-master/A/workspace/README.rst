schedule
========

An in-process scheduler for periodic jobs with a human-friendly syntax.
It has no runtime dependencies besides an optional ``pytz`` for named time
zones.

.. code-block:: python

    import time
    import schedule

    def job():
        print("I'm working...")

    schedule.every(10).minutes.do(job)
    schedule.every().hour.do(job)
    schedule.every().day.at("10:30").do(job)
    schedule.every(5).to(10).minutes.do(job)
    schedule.every().monday.do(job)
    schedule.every().day.at("12:42", "Europe/Amsterdam").do(job)

    while True:
        schedule.run_pending()
        time.sleep(1)

Tags, cancellation and the decorator:

.. code-block:: python

    schedule.every().second.do(job).tag("daily", "reports")
    schedule.get_jobs("reports")
    schedule.clear("reports")

    @schedule.repeat(schedule.every().minute)
    def tick():
        ...

A job that returns ``schedule.CancelJob`` is unscheduled.

Development
-----------

.. code-block:: sh

    pip install -e .
    pytest
