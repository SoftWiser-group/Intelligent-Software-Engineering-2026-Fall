schedule
========

.. image:: https://img.shields.io/badge/python-3.7%20--%203.12-blue

Python job scheduling for humans. Run Python functions (or any other
callable) periodically with a simple, human-friendly syntax.

An in-process scheduler for periodic jobs that uses the builder pattern
for configuration. Schedule lets you run Python functions periodically
at predetermined intervals using a simple, human-friendly syntax.

- A simple to use API for scheduling jobs, with a friendly syntax.
- Very lightweight and no external dependencies.
- Excellent test coverage.
- Tested on Python 3.7 through 3.12.

Usage
-----

.. code-block:: python

    import schedule
    import time

    def job():
        print("I'm working...")

    schedule.every(10).minutes.do(job)
    schedule.every().hour.do(job)
    schedule.every().day.at("10:30").do(job)
    schedule.every(5).to(10).minutes.do(job)
    schedule.every().monday.do(job)
    schedule.every().wednesday.at("13:15").do(job)
    schedule.every().minute.at(":17").do(job)

    def job_with_argument(name):
        print(f"I am {name}")

    schedule.every(10).seconds.do(job_with_argument, name="Peter")

    while True:
        schedule.run_pending()
        time.sleep(1)

Jobs can be tagged, retrieved, cancelled and cleared:

.. code-block:: python

    schedule.every().day.do(job).tag("daily-tasks", "guest")
    schedule.get_jobs("guest")
    schedule.clear("guest")
    schedule.cancel_job(job)

Jobs can also be defined with the ``@repeat`` decorator:

.. code-block:: python

    from schedule import every, repeat, run_pending

    @repeat(every(10).minutes)
    def job():
        print("I'm a periodic job!")

Errors are reported through ``ScheduleError``, ``ScheduleValueError``
and ``IntervalError``; a job may unschedule itself by returning
``schedule.CancelJob``.

Installation
------------

.. code-block:: bash

    pip install .

To install the full development/verification toolchain (pytest,
pytest-cov, pytest-flake8, Sphinx, black, mypy, pytz, ...):

.. code-block:: bash

    pip install -e .[dev]

License
-------

MIT License. See ``LICENSE.txt``.
