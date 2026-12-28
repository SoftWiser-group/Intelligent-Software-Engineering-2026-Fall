Retrying
========

Retrying adds configurable retry behavior to synchronous Python functions.
It supports Python 3.10 and later and depends on ``six>=1.7.0``.

Installation
------------

.. code-block:: console

   python -m pip install .

Usage
-----

Use ``@retry`` or ``@retry()`` for the default policy. This policy retries
ordinary exceptions immediately, continues until an attempt succeeds, and
accepts every return value. To bound the number of calls, configure a stop
limit explicitly. The limit includes the initial call.

.. code-block:: python

   from retrying import retry

   @retry(stop_max_attempt_number=3, wait_fixed=1000)
   def load(path):
       with open(path, encoding="utf-8") as source:
           return source.read()

For direct calls, pass the target function followed by its arguments to
``Retrying.call``.

.. code-block:: python

   from retrying import Retrying, RetryError

   policy = Retrying(stop_max_attempt_number=3,
                     wait_exponential_multiplier=50,
                     wait_exponential_max=500,
                     retry_on_exception=(OSError,),
                     retry_on_result=lambda value: value is None,
                     wrap_exception=True)

   try:
       result = policy.call(dict.get, {"ready": 42}, "ready")
   except RetryError as error:
       print(error.last_attempt.attempt_number)

Policies
--------

Durations are measured in milliseconds. ``stop_func(attempt, elapsed_ms)``
and ``wait_func(attempt, elapsed_ms)`` override named and combined strategies.
A stop function returns a truthy value to end retries. A wait function returns
the delay before the next attempt. Attempt numbers start at one. A named
strategy can be supplied as ``stop="stop_after_attempt"`` or
``wait="fixed_sleep"``. Without an override, either configured stop limit can
end retries, and the largest enabled wait applies.

* ``stop_after_attempt`` uses ``stop_max_attempt_number`` (default 5 when
  selected by name). ``stop_after_delay`` uses ``stop_max_delay`` (default
  100). The delay is measured with a monotonic clock and checked after a
  rejected attempt. A running function or sleep can take the call past
  this threshold.
* ``no_sleep`` returns zero. ``fixed_sleep`` uses ``wait_fixed`` (default
  1000 when selected by name).
* ``random_sleep`` draws an integer from the inclusive range given by
  ``wait_random_min`` and ``wait_random_max`` (defaults 0 and 1000).
* ``incrementing_sleep`` starts at ``wait_incrementing_start`` (default 0)
  on the first retry and adds ``wait_incrementing_increment`` (default 100)
  per attempt, capped at ``wait_incrementing_max``. Set a start or increment
  to enable it without a named strategy.
* ``exponential_sleep`` multiplies ``wait_exponential_multiplier`` (default 1)
  by two raised to the latest attempt number and caps the wait at
  ``wait_exponential_max``. The default cap for both backoff strategies is
  ``MAX_WAIT``.
* ``wait_jitter_max`` adds a random delay from zero up to the configured maximum
  each time another attempt is scheduled.

Compare two ``Retrying`` instances with ``==`` to check whether they have the
same active built-in strategies and settings, predicates, hooks, wrapping and
jitter. Share the same callable when comparing policies with a custom hook or
predicate.

Outcomes and callbacks
----------------------

``retry_on_exception`` accepts an exception class, a tuple of exception
classes, or a predicate that takes the raised exception. The helper
``_retry_if_exception_of_type`` creates a predicate from a class or a tuple.
``retry_on_result`` accepts a predicate that takes a returned value. In both
cases a truthy predicate result requests a retry. ``Retrying.always_reject``
and ``Retrying.never_reject`` are available as predicates.

If an exception is outside the retry filter or the policy reaches a stop
limit, the original exception is raised with its traceback. With
``wrap_exception=True``, the library raises ``RetryError`` with the original
exception as its cause. Exhaustion on a rejected return value always raises
``RetryError``. Its ``last_attempt`` is an ``Attempt`` with a ``value``,
``attempt_number``, and ``has_exception`` flag. Calling ``last_attempt.get()``
returns the stored result or raises the saved exception.

Both ``before_attempts`` and ``after_attempts`` receive the attempt number.
They run immediately before and after each target call, including the final
one. Use separate ``Retrying`` instances for concurrent calls.

Examples and tests
------------------

.. code-block:: console

   python examples.py
   python setup.py test
