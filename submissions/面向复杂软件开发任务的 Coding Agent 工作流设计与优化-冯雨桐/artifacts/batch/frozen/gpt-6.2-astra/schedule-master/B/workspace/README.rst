schedule
========

Install this project with ``python -m pip install .``. Register a callable and poll the scheduler from your application's main loop.

.. code-block:: python

    import time
    import schedule

    @schedule.repeat(schedule.every().day.at("10:30", "Asia/Tokyo"))
    def daily_report():
        print("Report due")

    while True:
        schedule.run_pending()
        time.sleep(1)

Each poll executes due jobs sequentially in order of their scheduled times. A late poll runs each due job once. Callback exceptions propagate to the caller. Job timestamps are expressed in local time, including when a wall-clock schedule uses a named time zone.

Use ``schedule.Scheduler()`` for an independent job registry. Call ``job.tag("reports")`` to add a job to a group and ``scheduler.clear("reports")`` to remove the group. A callable can also return ``schedule.CancelJob`` to remove itself after execution.

Run the tests with ``python -m unittest discover -s tests``.
