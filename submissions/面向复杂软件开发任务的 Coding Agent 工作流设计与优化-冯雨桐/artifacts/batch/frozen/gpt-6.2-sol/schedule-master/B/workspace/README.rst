schedule
========

``schedule`` runs Python callables periodically in the current process. Install
from this directory with ``python -m pip install .``. For named time zones on
Python 3.7 or 3.8, install with ``python -m pip install '.[timezone]'``.

.. code-block:: python

   import time
   import schedule

   @schedule.repeat(schedule.every().day.at("10:30"))
   def update():
       print("Daily update")

   schedule.every(5).to(10).minutes.do(print, "Refresh").tag("refresh")

   while True:
       schedule.run_pending()
       time.sleep(1)

``run_pending()`` runs due jobs in order. Each due job runs once per poll,
even if several intervals have elapsed. ``run_all()`` runs a snapshot of
all jobs immediately. Jobs run sequentially, and callback exceptions
propagate to the caller.

Pass a time zone to ``at()`` with, for example,
``schedule.every().day.at("10:30", "America/New_York")``. The scheduler
reports ``next_run`` as a naive datetime in the system's local time.

Use ``get_jobs(tag)`` and ``clear(tag)`` to manage groups of jobs, or
``cancel_job(job)`` to remove a single job. A callback can return
``schedule.CancelJob`` to remove itself. Use ``until()`` to set an inclusive
execution deadline.

Run the test suite with ``python -m unittest discover -s tests``.
