========
Retrying
========

Retrying is a general-purpose retrying library for Python, written to
simplify the task of adding retry behavior to just about anything. It is
useful in distributed systems, network requests and database operations,
providing flexible retry strategies and robust error handling.

Features
========

- General decorator API: add retry logic with ``@retry`` or ``@retry(...)``
- Configurable stop conditions (max attempts, max delay, custom stop functions)
- Customizable waiting strategies (fixed, random, incrementing, exponential
  backoff, custom wait functions, jitter)
- Intelligent retry judgment for specific exceptions and return results
- Exception wrapping that preserves the original exception information
- Lifecycle callbacks (``before_attempts`` / ``after_attempts``)

Installation
============

.. code-block:: bash

    pip install .

The only runtime dependency is ``six>=1.7.0``.

Basic Usage
===========

.. code-block:: python

    from retrying import retry

    @retry
    def never_fails():
        return "success"

    # Retry at most 3 times, waiting 1 second between attempts
    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def unstable():
        ...

Stop Conditions
===============

Stop functions accept ``(previous_attempt_number, delay_since_first_attempt_ms)``
and return ``True`` to stop retrying.

.. code-block:: python

    from retrying import retry, Retrying

    @retry(stop_max_attempt_number=3)      # stop after 3 attempts
    def f(): ...

    @retry(stop_max_delay=5000)            # stop after 5 seconds
    def g(): ...

    @retry(stop_func=lambda attempts, delay: attempts >= 5 or delay >= 3000)
    def h(): ...

When multiple stop conditions are configured, any one of them triggers a stop.

Waiting Strategies
==================

All wait values are in **milliseconds**. When multiple strategies are
configured, the largest computed wait wins.

.. code-block:: python

    @retry(wait_fixed=2000)
    def fixed(): ...

    @retry(wait_random_min=1000, wait_random_max=2000)
    def randomized(): ...

    @retry(wait_incrementing_start=0, wait_incrementing_increment=100,
           wait_incrementing_max=5000)
    def incremental(): ...

    @retry(wait_exponential_multiplier=1, wait_exponential_max=10000)
    def exponential(): ...

    # Add random jitter of 0-500 ms on top of the base wait
    @retry(wait_fixed=1000, wait_jitter_max=500)
    def with_jitter(): ...

Exception Handling
==================

.. code-block:: python

    from retrying import retry, RetryError, _retry_if_exception_of_type

    @retry(retry_on_exception=_retry_if_exception_of_type(IOError))
    def file_operation(): ...

    # A type or tuple of types may be passed directly
    @retry(retry_on_exception=(IOError, ValueError))
    def either(): ...

    # Wrap the final exception in RetryError, preserving the original
    @retry(retry_on_exception=_retry_if_exception_of_type(ValueError),
           wrap_exception=True, stop_max_attempt_number=3)
    def data_processing(): ...

Non-matching exceptions are raised immediately without retrying.

Result Verification
===================

.. code-block:: python

    def retry_if_result_none(result):
        return result is None

    @retry(retry_on_result=retry_if_result_none, stop_max_attempt_number=5)
    def api_call(): ...

When retries are exhausted on a rejected *result*, a ``RetryError`` is
raised carrying the last ``Attempt`` (``e.last_attempt.get()``).

Using the Retrying Class Directly
=================================

.. code-block:: python

    from retrying import Retrying

    r = Retrying(stop_max_attempt_number=5,
                 wait_exponential_multiplier=1,
                 wait_exponential_max=10000)
    result = r.call(some_function, arg1, kwarg=value)

Callbacks
=========

.. code-block:: python

    @retry(stop_max_attempt_number=3,
           before_attempts=lambda n: print("starting attempt", n),
           after_attempts=lambda n: print("completed attempt", n))
    def with_hooks(): ...

Configuration Equivalence
=========================

.. code-block:: python

    from retrying import Retrying, retry_configs_equivalent

    a = Retrying(stop_max_attempt_number=3, wait_fixed=100)
    b = Retrying(stop_max_attempt_number=3, wait_fixed=100)
    assert retry_configs_equivalent(a, b)   # also: a == b

Notes
=====

- The ``Retrying`` object is not thread-safe; create independent instances
  when retrying from multiple threads.
- See ``examples.py`` for runnable demonstrations and ``test_retrying.py``
  for the full behavioral test suite (``python -m pytest``).
- ``python setup.py verify`` smoke-checks that all functional modules work.

License
=======

Apache License 2.0. See ``LICENSE`` and ``NOTICE``.
