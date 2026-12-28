Retrying
=========================

Retrying is an Apache 2.0 licensed general-purpose retrying library, written
in Python, to simplify the task of adding retry behavior to just about
anything.

Installation
------------

.. code-block:: bash

    $ pip install .

Usage
-----

.. code-block:: python

    from retrying import retry, Retrying, RetryError

    @retry
    def never_give_up_never_surrender():
        print("Retry forever ignoring Exceptions, don't wait between retries")

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def stop_after_3_attempts_waiting_1s():
        print("Stopping after 3 attempts, waiting 1 second between them")

    @retry(wait_exponential_multiplier=1000, wait_exponential_max=10000)
    def wait_exponential_1000():
        print("Wait 2^x * 1000 ms between retries, up to 10 seconds")

    def retry_if_io_error(exception):
        return isinstance(exception, IOError)

    @retry(retry_on_exception=retry_if_io_error, wrap_exception=True)
    def only_raise_retry_error_when_not_io_error():
        print("Retry on IOError; any other error is wrapped in RetryError")

    def retry_if_result_none(result):
        return result is None

    @retry(retry_on_result=retry_if_result_none)
    def might_return_none():
        print("Retry forever ignoring Exceptions with no wait if return value is None")

    # Functional form
    result = Retrying(stop_max_attempt_number=3).call(might_return_none)

Stopping
~~~~~~~~

- ``stop_max_attempt_number``: stop after this many attempts.
- ``stop_max_delay``: stop once this many milliseconds have passed since the
  first attempt.
- ``stop_func(attempt_number, delay_ms)``: custom predicate.

With no stop arguments the call retries forever.

Waiting
~~~~~~~

All values are milliseconds.

- ``wait_fixed``
- ``wait_random_min`` / ``wait_random_max``
- ``wait_incrementing_start`` / ``wait_incrementing_increment`` /
  ``wait_incrementing_max``
- ``wait_exponential_multiplier`` / ``wait_exponential_max``
  (``multiplier * 2 ** attempt_number``)
- ``wait_jitter_max``: adds ``random(0, wait_jitter_max)`` to the wait.
- ``wait_func(attempt_number, delay_ms)``: custom wait.

When several wait strategies are configured, the largest value wins.

Retrying on exceptions and results
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- ``retry_on_exception``: a predicate taking the exception, or a tuple of
  exception types. Defaults to retrying on every exception.
- ``retry_on_result``: a predicate taking the return value. Defaults to never
  retrying on results.
- ``wrap_exception=True``: raise ``RetryError`` (holding the last
  ``Attempt``) instead of the original exception.

Callbacks
~~~~~~~~~

- ``before_attempts(attempt_number)`` runs before every attempt.
- ``after_attempts(attempt_number)`` runs after every rejected attempt.

``Retrying`` objects are not thread-safe; create one per thread.

Running the tests
-----------------

.. code-block:: bash

    $ pip install pytest
    $ pytest test_retrying.py
