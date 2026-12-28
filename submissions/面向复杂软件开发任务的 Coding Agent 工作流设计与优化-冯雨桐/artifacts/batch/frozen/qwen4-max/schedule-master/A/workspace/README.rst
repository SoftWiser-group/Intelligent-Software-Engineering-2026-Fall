schedule
========

.. image:: https://img.shields.io/badge/python-3.7%20--%203.12-blue

Python job scheduling for humans. Run Python functions (or any other
callable) periodically at pre-determined intervals using a simple,
human-friendly syntax.

An in-process scheduler for periodic jobs that uses the builder pattern
for configuration. Schedule lets you run Python functions periodically at
pre-determined intervals using a simple, human-friendly syntax.

- A simple to use API for scheduling jobs, with a builder pattern.
- Very lightweight and no external processes required.
- Excellent test coverage.
- Tested on Python 3.7 through 3.12.

Installation
------------

.. code-block:: bash

    $ pip install .

To also install the development/testing/documentation tool chain:

.. code-block:: bash

    $ pip install .[dev]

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
    schedule.every().day.at("10:30", "Europe/Amsterdam").do(job)

    while True:
        schedule.run_pending()
        time.sleep(1)

Decorators
~~~~~~~~~~

.. code-block:: python

    from schedule import every, repeat, run_pending

    @repeat(every(10).minutes, "world")
    def hello(name):
        print("Hello", name)

Tags and cancellation
~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    schedule.every().day.do(job).tag("daily-tasks")
    schedule.get_jobs("daily-tasks")
    schedule.clear("daily-tasks")

    def job_that_cancels_itself():
        return schedule.CancelJob

    schedule.every().day.do(job_that_cancels_itself)

Running the tests
-----------------

.. code-block:: bash

    $ python -m pytest

License
-------

MIT License. See ``LICENSE.txt``.
