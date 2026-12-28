History
=======

1.0.0
-----

* Initial release of the Retrying toolkit.
* ``@retry`` decorator supporting both ``@retry`` and ``@retry(...)`` syntax.
* ``Retrying`` class with ``call()`` for functional use.
* Stop conditions: ``stop_max_attempt_number``, ``stop_max_delay``,
  ``stop_func``.
* Waiting strategies: fixed, random, incrementing, exponential backoff,
  ``wait_func`` and jitter (``wait_jitter_max``).
* Exception handling: ``retry_on_exception`` (callable or tuple of types),
  ``_retry_if_exception_of_type`` helper, ``wrap_exception``.
* Result verification via ``retry_on_result`` with ``never_reject`` /
  ``always_reject`` presets.
* ``Attempt`` result encapsulation and ``RetryError`` failure reporting.
* ``before_attempts`` / ``after_attempts`` lifecycle callbacks.
* ``retry_configs_equivalent`` helper to compare two configurations.
