Retrying
========

Retrying is a general-purpose Python library that adds retry behavior to any
callable. It supports decorator syntax and direct use of the ``Retrying``
class, with configurable stop conditions, wait strategies, exception filters,
and result checks.

Install
-------

.. code-block:: bash

    pip install .

Quick use
---------

.. code-block:: python

    from retrying import retry, Retrying, RetryError, Attempt

    @retry
    def simple_function():
        return "success"

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def configured_function():
        return "success"

    retrying = Retrying(stop_max_attempt_number=5, wait_exponential_multiplier=1)
    result = retrying.call(configured_function)

``stop_max_attempt_number`` limits attempts. ``wait_fixed``,
``wait_random_min`` / ``wait_random_max``, ``wait_incrementing_start``, and
``wait_exponential_multiplier`` select the wait strategy. ``retry_on_exception``
accepts a predicate or a tuple of exception types. ``retry_on_result`` retries
when the predicate returns true. ``wrap_exception=True`` raises ``RetryError``
instead of the original exception after the last attempt.

See ``examples/basic_retry.py`` for decorator usage, ``IOError`` versus
``ValueError`` filtering, exception wrapping, and result retries.
