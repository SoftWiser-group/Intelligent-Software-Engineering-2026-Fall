Retrying
========

Retrying is an Apache 2.0 licensed general-purpose retrying library, written
in Python, that adds retry behavior to just about anything.

Features
--------

- ``@retry`` decorator, usable bare or with arguments
- Stop after a number of attempts or a total delay (milliseconds)
- Fixed, random, incrementing and exponential waits, plus jitter
- Retry on specific exceptions, on a custom predicate, or on the return value
- Optional wrapping of the final failure in ``RetryError``
- ``before_attempts`` / ``after_attempts`` callbacks

Installation
------------

.. code-block:: bash

    $ pip install .

The only runtime dependency is ``six>=1.7.0``.

Usage
-----

.. code-block:: python

    from retrying import retry, Retrying, RetryError

With no arguments, ``@retry`` retries forever on any exception, without
waiting between attempts:

.. code-block:: python

    @retry
    def never_give_up_never_surrender():
        print("Retry forever ignoring Exceptions, don't wait between retries")

Stopping
~~~~~~~~

.. code-block:: python

    @retry(stop_max_attempt_number=7)
    def stop_after_7_attempts():
        print("Stopping after 7 attempts")

    @retry(stop_max_delay=10000)
    def stop_after_10_s():
        print("Stopping after 10 seconds")

    def custom_stop(attempt_number, delay_since_first_attempt_ms):
        return attempt_number >= 5 or delay_since_first_attempt_ms >= 3000

    @retry(stop_func=custom_stop)
    def stop_custom():
        pass

Waiting
~~~~~~~

All wait values are in milliseconds. If you set several wait strategies,
the longest wait is used. ``wait_func`` replaces all of them.

.. code-block:: python

    @retry(wait_fixed=2000)
    def wait_2_s():
        print("Wait 2 second between retries")

    @retry(wait_random_min=1000, wait_random_max=2000)
    def wait_random_1_to_2_s():
        print("Randomly wait 1 to 2 seconds between retries")

    @retry(wait_incrementing_start=500, wait_incrementing_increment=100)
    def wait_incrementing():
        print("Wait 500ms, 600ms, 700ms, ... between retries")

    @retry(wait_exponential_multiplier=1000, wait_exponential_max=10000)
    def wait_exponential_1000():
        print("Wait 2^x * 1000 ms between retries, up to 10 seconds")

    @retry(wait_fixed=1000, wait_jitter_max=200)
    def wait_with_jitter():
        print("Wait 1000ms plus up to 200ms of random jitter")

Exceptions
~~~~~~~~~~

.. code-block:: python

    def retry_if_io_error(exception):
        """Return True if we should retry (in this case when it's an IOError)."""
        return isinstance(exception, IOError)

    @retry(retry_on_exception=retry_if_io_error)
    def might_io_error():
        print("Retry forever on IOError; raise any other error at once")

    @retry(retry_on_exception=(IOError, OSError), stop_max_attempt_number=3)
    def tuple_of_types():
        print("A tuple of exception types works too")

    @retry(retry_on_exception=retry_if_io_error, wrap_exception=True)
    def only_raise_retry_error_when_not_io_error():
        print("Failures are raised as RetryError; the original is in last_attempt")

When retrying stops, the last exception is re-raised unchanged with its
original traceback. With ``wrap_exception=True``, a ``RetryError`` is raised
instead, and its ``last_attempt`` attribute holds the final ``Attempt``.

Results
~~~~~~~

.. code-block:: python

    def retry_if_result_none(result):
        """Return True if we should retry (in this case when result is None)."""
        return result is None

    @retry(retry_on_result=retry_if_result_none, stop_max_attempt_number=3)
    def might_return_none():
        print("Retry while the return value is None")

If retrying stops because of a rejected result, a ``RetryError`` is raised.

Callbacks
~~~~~~~~~

.. code-block:: python

    def before(attempt_number):
        print("Starting attempt", attempt_number)

    def after(attempt_number):
        print("Attempt", attempt_number, "was rejected")

    @retry(stop_max_attempt_number=3, before_attempts=before, after_attempts=after)
    def with_callbacks():
        pass

``before_attempts`` runs before every attempt. ``after_attempts`` runs after
each rejected attempt, before the stop condition is checked.

The ``Retrying`` class
~~~~~~~~~~~~~~~~~~~~~~

The ``Retrying`` class takes the same arguments as the decorator:

.. code-block:: python

    retrying = Retrying(stop_max_attempt_number=5,
                        wait_exponential_multiplier=1,
                        wait_exponential_max=10000,
                        retry_on_exception=(IOError,))
    result = retrying.call(unreliable_function, "arg", key="value")

A ``Retrying`` instance is not thread-safe. Create one instance per thread.
The decorator already creates a new instance for every call.

Running the tests
-----------------

.. code-block:: bash

    $ pip install pytest
    $ pytest tests
