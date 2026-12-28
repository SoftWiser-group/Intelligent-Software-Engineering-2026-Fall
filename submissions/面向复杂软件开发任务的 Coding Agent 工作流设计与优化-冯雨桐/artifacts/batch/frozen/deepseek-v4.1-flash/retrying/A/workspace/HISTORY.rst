History
=======

1.3.4
-----

* Provide the unified ``retry``, ``Retrying``, ``RetryError`` and ``Attempt``
  API from ``retrying.py``.
* Support fixed, random, incrementing and exponential wait strategies.
* Support maximum-attempt, maximum-delay, method-name and custom stop
  conditions.
* Support exception, exception-type, tuple-of-types and result predicates.
* Add exception wrapping and before/after attempt callbacks.
* Add jitter to any selected wait strategy.
* Package as an installable module with a declarative ``setup.py`` and a
  ``verify`` command that exercises the core API.
