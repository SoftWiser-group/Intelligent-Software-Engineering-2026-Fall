History
=======

1.2.2
-----

* Core scheduling engine with interval, weekday, tag, cancellation, deadline,
  decorator, and timezone-aware scheduling support.
* ``Job.at()`` accepts either a ``tzinfo`` instance or an IANA timezone name
  such as ``"UTC"``.
* Added regression coverage for timezone names, tags, randomized ranges,
  deadlines, weekday schedules, decorator arguments, and execution failures.
