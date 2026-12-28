.. :changelog:

History
-------

1.2.0
+++++

- Job management: tags, cancellation, clearing, ``CancelJob``.
- ``@repeat`` decorator.
- ``next_run()`` and ``idle_seconds()``.
- Weekday scheduling (``every().monday`` ... ``every().sunday``).
- ``at()`` validation for daily, hourly and minutely jobs; ``at(time, tz)``
  time zone support via pytz (``pip install schedule[timezone]``).
- ``to()`` for randomized intervals and ``until()`` deadlines.
