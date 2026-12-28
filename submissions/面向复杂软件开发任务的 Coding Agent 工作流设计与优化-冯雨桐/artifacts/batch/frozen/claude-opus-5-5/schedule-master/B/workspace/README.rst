schedule
========

Python job scheduling for humans. Run Python functions (or any other
callable) periodically using a friendly syntax.

- A simple to use API for scheduling jobs, made for humans.
- In-process scheduler for periodic jobs. No extra processes needed.
- Very lightweight and no external dependencies.
- Tested on Python 3.7 to 3.12.

Usage
-----

.. code-block:: bash

    $ pip install schedule

.. code-block:: python

    import schedule
    import time

    def job():
        print("I'm working...")

    schedule.every(10).minutes.do(job)
    schedule.every().hour.do(job)
    schedule.every().day.at("10:30").do(job)

    @schedule.repeat(schedule.every().minute)
    def decorated_job():
        print("Decorated job running")

    while True:
        schedule.run_pending()
        time.sleep(1)
