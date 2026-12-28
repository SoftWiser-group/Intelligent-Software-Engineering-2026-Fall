Retrying
========

Retrying is a general-purpose retry library for Python. It adds retry
behaviour to any function, as a decorator or through a direct call.

Install::

    pip install .

Usage::

    from retrying import retry, Retrying, RetryError

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def unreliable():
        ...

    # Direct call
    result = Retrying(stop_max_attempt_number=5,
                      wait_exponential_multiplier=100,
                      wait_exponential_max=10000).call(unreliable)

All times are in milliseconds.

Behaviour
---------

* A stop condition or wait strategy is active only when its argument is
  passed. With no stop arguments, retrying never stops. With no wait
  arguments, retries happen immediately.
* Active stop conditions combine with OR. The wait is the longest of the
  active wait strategies. ``stop_func`` and ``wait_func`` override them.
* ``wait_jitter_max`` adds a random 0 to N ms to each wait.
* ``retry_on_exception`` takes a callable, an exception class or a tuple of
  classes. By default every exception is retried.
* ``retry_on_result`` takes a callable. By default results are accepted.
* When attempts run out, the last exception is re-raised unchanged. With
  ``wrap_exception=True``, or when the last attempt was a rejected result, a
  ``RetryError`` is raised. Its ``last_attempt`` holds the details.
* ``before_attempts(n)`` runs before every attempt. ``after_attempts(n)``
  runs after each rejected attempt.
* ``retry_configs_equal(a, b)`` (also ``a == b``) compares two ``Retrying``
  configurations.

A ``Retrying`` object is not thread-safe to share state through hooks. Create
one per thread if the hooks hold state.

Tests
-----

::

    pip install pytest
    python -m pytest test_retrying.py
