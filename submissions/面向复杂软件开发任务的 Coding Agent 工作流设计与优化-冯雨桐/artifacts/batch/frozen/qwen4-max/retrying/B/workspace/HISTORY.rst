History
=======

1.0.0
-----

- General decorator API supporting both ``@retry`` and ``@retry()`` syntax.
- ``Retrying`` class with ``call(fn, *args, **kwargs)`` retry loop.
- Stop conditions: ``stop_max_attempt_number``, ``stop_max_delay``,
  ``stop_func`` and named strategies; any configured condition stops.
- Waiting strategies: fixed, random, incrementing (capped), exponential
  backoff (overflow-safe capping), ``wait_func``, named strategies and
  additive jitter (``wait_jitter_max``); largest configured wait wins.
- Exception handling: retry on all exceptions by default, exception
  type/tuple filters via ``_retry_if_exception_of_type``, custom
  predicates, and ``wrap_exception`` preserving original error context.
- Result verification via ``retry_on_result`` with ``never_reject`` /
  ``always_reject`` presets.
- ``Attempt`` and ``RetryError`` result encapsulation with full context.
- Lifecycle callbacks ``before_attempts`` / ``after_attempts``.
- Configuration equivalence: ``Retrying.__eq__`` and
  ``retry_configs_equivalent``.
- Installable packaging (``pip install .``) depending on ``six>=1.7.0``.
