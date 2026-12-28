History
=======

1.2.0 (2024-01-01)
------------------

- In-process periodic job scheduler with a human-friendly builder API.
- Time units: seconds, minutes, hours, days and weeks (with weekday names).
- ``.at()`` scheduling at specific times, with optional time zone support
  (``pytz``).
- Randomized intervals via ``.to()``.
- Job expiration via ``.until()``.
- Job tagging, retrieval (``get_jobs``), cancellation (``cancel_job``,
  ``CancelJob``) and clearing (``clear``).
- Execution status tracking: ``last_run``, ``next_run``, ``should_run``,
  ``idle_seconds``.
- ``@repeat`` decorator for defining periodic tasks.
- Exception hierarchy: ``ScheduleError``, ``ScheduleValueError``,
  ``IntervalError``.
- Typed package (``py.typed``), installable via ``pip install .``.
