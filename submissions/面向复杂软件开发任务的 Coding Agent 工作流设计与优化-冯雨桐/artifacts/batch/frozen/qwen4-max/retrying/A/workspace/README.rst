Retrying
========

Retrying is a general purpose retrying library for Python. It can add retry
behavior to **any** function, either via the ``@retry`` decorator or by
calling a ``Retrying`` object directly. It is useful for distributed systems,
network requests, database operations and any other unstable operation.

Features
--------

* General decorator API: ``@retry`` and ``@retry(...)`` syntaxes.
* Configurable stop conditions: maximum number of attempts
  (``stop_max_attempt_number``), maximum delay (``stop_max_delay``) or a
  custom ``stop_func``.
* Customizable waiting strategies: fixed, random, incrementing, exponential
  backoff, custom ``wait_func``, plus optional random jitter
  (``wait_jitter_max``).
* Intelligent retry decisions based on exception types
  (``retry_on_exception``) or return values (``retry_on_result``).
* Exception wrapping (``wrap_exception=True``) into ``RetryError`` while
  preserving the original exception information.
* Lifecycle callbacks: ``before_attempts`` and ``after_attempts``.

All wait/delay values are expressed in **milliseconds**.

Installation
------------

.. code-block:: bash

    pip install .

Dependencies: ``six>=1.7.0`` (declared in ``setup.py``).

Quick start
-----------

.. code-block:: python

    from retrying import retry, Retrying, RetryError, Attempt

    # Bare decorator syntax
    @retry
    def unstable():
        ...

    # Configured decorator: retry at most 3 times, wait 1 second between tries
    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def unstable():
        ...

    # Direct use of the Retrying class
    r = Retrying(stop_max_attempt_number=5,
                 wait_exponential_multiplier=1,
                 wait_exponential_max=10000)
    result = r.call(unstable)

Retry on specific exceptions
----------------------------

.. code-block:: python

    from retrying import retry, _retry_if_exception_of_type

    @retry(retry_on_exception=_retry_if_exception_of_type(IOError))
    def file_operation():
        ...

    # A tuple of exception types works too
    @retry(retry_on_exception=(IOError, ValueError), wrap_exception=True)
    def data_processing():
        ...

Retry on results
----------------

.. code-block:: python

    @retry(retry_on_result=lambda result: result is None)
    def api_call():
        ...

Callbacks
---------

.. code-block:: python

    @retry(stop_max_attempt_number=3,
           before_attempts=lambda n: print("starting attempt", n),
           after_attempts=lambda n: print("finished attempt", n))
    def unstable():
        ...

Configuration equivalence
-------------------------

``retry_configs_equivalent(a, b)`` compares two ``Retrying`` configurations,
including their effective stop conditions and waiting strategies.

Verification and tests
----------------------

.. code-block:: bash

    python setup.py verify   # smoke-test every functional module
    python -m pytest -q      # run the full test suite
    python examples.py       # runnable usage examples

Notes
-----

* A ``Retrying`` object is not thread-safe; create independent instances when
  retrying from multiple threads.
* When retries are exhausted, the last exception is re-raised with its
  original traceback; with ``wrap_exception=True`` (or when rejecting based
  on results) a ``RetryError`` holding the last ``Attempt`` is raised instead.
