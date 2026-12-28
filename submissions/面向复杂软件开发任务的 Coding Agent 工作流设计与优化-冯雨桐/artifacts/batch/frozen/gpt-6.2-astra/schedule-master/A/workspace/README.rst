schedule
========

Use ``schedule`` to run Python callables periodically in the calling process.
Install the project with ``python -m pip install .``. Run the test suite with
``python -m pytest`` or measure coverage with ``python -m pytest --cov=schedule``.

Daily reminders
---------------

This loop prints a reminder at 10:30 in London each day. The scheduler also
accepts a ``pytz`` timezone object. Omitting the zone uses local time.

.. code-block:: python

    import time
    import schedule

    @schedule.repeat(schedule.every().day.at("10:30", "Europe/London"))
    def remind():
        print("Check the overnight report")

    while True:
        schedule.run_pending()
        time.sleep(1)

Managing jobs
-------------

Register a job with ``schedule.every(5).to(10).minutes.do(refresh).tag("cache")``.
The scheduler chooses a fresh interval, including either endpoint, after each run.
Use ``schedule.get_jobs("cache")`` to retrieve matching jobs, ``schedule.clear("cache")``
to remove them, or ``schedule.cancel_job(job)`` to remove one. A callback can
also return ``schedule.CancelJob``. Use ``schedule.Scheduler()`` for an independent
job list.

``job.last_run`` records the last successful execution. ``job.next_run`` and
``schedule.next_run()`` report local datetimes, including for jobs configured
in another zone. ``schedule.idle_seconds()`` returns the time until the earliest
job or ``None`` when the queue is empty.

``run_pending()`` invokes due callbacks serially in deadline order. After a
pause, each overdue job runs once. To overlap work, register callbacks that
submit work to a thread pool. A callback exception propagates to the caller
and leaves the job due for its next poll.
