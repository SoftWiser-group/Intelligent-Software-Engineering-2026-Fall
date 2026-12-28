schedule
========

``schedule`` runs periodic Python callables in the current process. Install
it with ``python -m pip install .`` and call ``run_pending()`` regularly to
execute due jobs.

.. code-block:: python

    import time
    import schedule

    @schedule.repeat(schedule.every(5).to(10).minutes, "check inbox")
    def report(message):
        print(message)

    schedule.every().day.at("10:30", "Europe/Paris").do(
        print, "daily report"
    ).tag("reports")

    while True:
        schedule.run_pending()
        time.sleep(1)

Each call to ``run_pending()`` runs a due job once, even if several intervals
have elapsed. Due jobs run sequentially in order of their scheduled time.
Exceptions raised by a callable propagate to the caller of ``run_pending()``
or ``run_all()``.

Use ``get_jobs(tag)`` to find jobs, ``clear(tag)`` to remove jobs by tag, or
``cancel_job(job)`` to remove one job. A callable can return ``CancelJob`` to
remove itself. ``Job.last_run`` and ``Job.next_run`` record local times, and
``idle_seconds()`` returns the seconds until the next job is due. Use
``Scheduler()`` to manage an independent collection of jobs.

Install ``python -m pip install '.[timezone]'`` to use named time zones with
``pytz``. Python 3.9 and later can also use system time zone data through
``zoneinfo``. During a daylight-saving transition, a repeated wall time
uses its first occurrence and a skipped wall time moves forward by the size
of the gap.

Install the test dependencies with ``python -m pip install '.[test,timezone]'``
and run ``python -m pytest``. Run ``python -m pytest --cov=schedule`` for a
coverage report.
