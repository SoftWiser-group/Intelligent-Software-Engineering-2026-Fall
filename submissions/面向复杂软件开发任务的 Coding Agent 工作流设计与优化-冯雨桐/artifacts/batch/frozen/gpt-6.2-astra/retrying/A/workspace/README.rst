Retrying
========

Retrying adds retry behavior to synchronous Python calls. Install the local
project with ``python -m pip install .``. Time settings use milliseconds.

A bounded retry
---------------

The following policy makes up to three calls, waiting one second between
calls that raise ``IOError``. Other exceptions propagate immediately.

.. code-block:: python

    from retrying import retry

    @retry(stop_max_attempt_number=3, wait_fixed=1000, retry_on_exception=IOError)
    def read_record(reader, key):
        return reader.read(key)

Both ``@retry`` and ``@retry()`` accept the first normal return and retry
exceptions indefinitely with zero delay. Specify a stop condition to bound
the retries. ``stop_max_attempt_number`` includes the initial call.

Retrying a result
-----------------

.. code-block:: python

    from retrying import Retrying, RetryError

    responses = iter([None, None, "ready"])
    poll = Retrying(stop_max_attempt_number=3, wait_exponential_multiplier=10,
                    retry_on_result=lambda value: value is None)
    try:
        print(poll.call(next, responses))
    except RetryError as error:
        print(error.last_attempt.attempt_number, error.last_attempt.get())

Choosing a strategy
-------------------

* Set ``stop_max_attempt_number`` or ``stop_max_delay``, or use both. The
  first satisfied limit ends a rejected call. Elapsed time includes calls and
  sleeps. The delay limit is checked after an attempt completes.
* ``wait_fixed`` sets a constant delay. ``wait_random_min`` and
  ``wait_random_max`` bound an inclusive random integer delay.
* ``wait_incrementing_start`` sets the first delay. Each subsequent delay
  adds ``wait_incrementing_increment``, up to ``wait_incrementing_max``.
* Exponential backoff after attempt ``n`` is ``wait_exponential_multiplier *
  2**n``, capped at ``wait_exponential_max``. Attempts start at one.
* When multiple waits are enabled, the longest applies. ``wait_jitter_max``
  adds a uniformly random delay between zero and that maximum.
* Select a strategy by name, e.g. ``stop="stop_after_attempt"`` or
  ``wait="fixed_sleep"``. Their default settings are five attempts and
  1000 ms respectively. ``stop="stop_after_delay"`` defaults to 100 ms.
* ``stop_func(attempt_number, elapsed_ms)`` returns a stop decision.
  ``wait_func(attempt_number, elapsed_ms)`` returns a delay in ms. Custom
  functions take precedence over named strategies and combined strategies.
* Compare configurations with ``policy_a == policy_b``. Comparison uses the
  configured settings, active strategies, filters and hooks. Reuse the same
  custom callback when comparing configurations that use it.

Outcomes and hooks
------------------

``retry_on_exception`` accepts an exception class, a tuple of classes, or a
predicate on the exception instance. ``retry_on_result`` takes a predicate
on the return value. A true predicate requests another attempt. The default
exception filter handles ``Exception`` subclasses. Interrupts propagate.

At exhaustion a rejected return value raises ``RetryError``. An exception
propagates with its traceback unless ``wrap_exception=True``, which wraps it
in ``RetryError`` and records the original cause. ``last_attempt`` contains
the attempt number and either the result or the exception information triple.
Calling ``last_attempt.get()`` retrieves the result or raises the exception.

``before_attempts(n)`` and ``after_attempts(n)`` run around each target
call, including the final call. Hook and predicate errors propagate directly.

Local verification
------------------

Run ``python setup.py verify`` or ``python -m unittest -v test_retrying``
for deterministic strategy and integration tests. Run ``python example.py``
to see exception-based and result-based retries in action.
