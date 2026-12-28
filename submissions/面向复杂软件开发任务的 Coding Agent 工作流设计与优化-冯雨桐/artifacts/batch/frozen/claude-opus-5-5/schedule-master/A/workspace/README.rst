schedule
========

Python job scheduling for humans. Run Python functions (or any other
callable) periodically using a friendly syntax.

- A simple to use API for scheduling jobs, made for humans.
- In-process scheduler for periodic jobs. No extra processes needed!
- Very lightweight and no external dependencies.
- Tested on Python 3.7 to 3.12.

Installation
------------

.. code-block:: bash

    $ pip install .
    $ pip install ".[timezone]"   # optional time zone support (pytz)
    $ pip install ".[dev]"        # test, lint and docs toolchain

Usage
-----

.. code-block:: python

    import schedule
    import time

    def job():
        print("I'm working...")

    schedule.every(10).seconds.do(job)
    schedule.every(10).minutes.do(job)
    schedule.every().hour.do(job)
    schedule.every().day.at("10:30").do(job)
    schedule.every(5).to(10).minutes.do(job)
    schedule.every().monday.do(job)
    schedule.every().wednesday.at("13:15").do(job)
    schedule.every().day.at("12:42", "Europe/Amsterdam").do(job)
    schedule.every().minute.at(":17").do(job)
    schedule.every().hour.until("18:30").do(job)

    @schedule.repeat(schedule.every().day.at("09:00"))
    def morning():
        print("Good morning")

    while True:
        schedule.run_pending()
        time.sleep(1)

Jobs can be tagged (``.tag("a", "b")``), retrieved with
``schedule.get_jobs(tag)``, removed with ``schedule.clear(tag)`` or
``schedule.cancel_job(job)``, and can unschedule themselves by returning
``schedule.CancelJob``.

Running the tests
-----------------

.. code-block:: bash

    $ pip install ".[dev]"
    $ pytest test_schedule.py

License
-------

MIT, see ``LICENSE.txt``.
