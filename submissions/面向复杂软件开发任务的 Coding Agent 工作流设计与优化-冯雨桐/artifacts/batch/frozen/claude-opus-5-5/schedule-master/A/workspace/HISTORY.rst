.. :changelog:

History
-------

1.2.2
+++++

- Compute the next run of time-zone aware jobs from the current time in
  the requested time zone.
- Package ships ``py.typed`` and is configured via ``pyproject.toml``.

1.2.0
+++++

- Support time zones in ``Job.at(time_str, tz)`` (requires ``pytz``).

1.1.0
+++++

- Added ``Job.until()`` to set a deadline after which a job is cancelled.
- Added ``@repeat`` decorator.
- Added ``Scheduler.get_jobs(tag)`` and ``Scheduler.get_next_run(tag)``.
