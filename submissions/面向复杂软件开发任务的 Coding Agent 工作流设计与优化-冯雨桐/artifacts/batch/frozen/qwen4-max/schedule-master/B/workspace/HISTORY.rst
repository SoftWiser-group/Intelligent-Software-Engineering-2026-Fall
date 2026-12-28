History
=======

1.2.0 (2024)
------------

- Timezone support for ``.at()`` via the optional ``pytz`` dependency.
- ``.until()`` to schedule a job only up to a deadline.
- Randomized intervals via ``every(A).to(B)``.
- Tag-based job management: ``tag``, ``get_jobs``, ``clear``.
- ``@repeat`` decorator for defining periodic jobs.
- ``CancelJob`` sentinel for self-cancelling jobs.
- ``py.typed`` marker and full type annotations.
- Installable packaging via ``pyproject.toml`` (PEP 621).

1.0.0 (2020)
------------

- Dropped Python 2 support; Python 3.6+ required.
- Weekday scheduling (``every().monday`` etc.).

0.6.0 (2019)
------------

- ``every().minute.at(":17")`` style time points.
- ``schedule.idle_seconds()`` helper.

0.1.0 (2013)
------------

- Initial release: ``every``, ``do``, ``run_pending``, ``run_all``.
