Retrying
========

Retrying adds configurable retries to synchronous Python functions. Install
from the project directory with ``python -m pip install .``. The package
supports Python 3.10 and later.

Decorators and direct calls
---------------------------

Use ``@retry`` or ``@retry()`` for the default policy. Pass options to
``@retry(...)`` to set a limit and a wait strategy.

.. code-block:: python

   from retrying import Attempt, RetryError, Retrying, retry

   @retry(stop_max_attempt_number=3, wait_fixed=1000, retry_on_exception=(IOError,))
   def read_text(path):
       with open(path, encoding="utf-8") as stream:
           return stream.read()

   policy = Retrying(
       stop_max_attempt_number=3,
       wait_exponential_multiplier=10,
       wait_exponential_max=100,
       retry_on_result=lambda value: value is None,
   )
   result = policy.call(next, iter([None, "ready"]))

Policy options
--------------

* Attempt limits count the first call. When both ``stop_max_attempt_number``
  and ``stop_max_delay`` are set, either limit can end retries after a rejected
  attempt. Omitting both leaves retries unbounded. The named ``stop_after_attempt``
  and ``stop_after_delay`` strategies default to five attempts and 100 ms.
* Waiting strategies include ``no_sleep``, ``fixed_sleep``, ``random_sleep``,
  ``incrementing_sleep``, and ``exponential_sleep``. When enabled through
  their parameters, the longest active wait applies. ``wait_jitter_max`` adds a
  random delay between zero and the supplied maximum. All durations use
  milliseconds.
* A ``stop_func`` or ``wait_func`` takes precedence over the corresponding
  named strategy and automatic settings. Each receives the last attempt
  number and elapsed milliseconds. A stop function returns a truth value,
  and a wait function returns milliseconds.
* Ordinary exceptions are retried by default. Set ``retry_on_exception`` to
  a tuple of exception types or a predicate to narrow the filter.
  The ``retry_on_result`` predicate defaults to accepting every value. Both
  predicates return true to request a retry.
* ``before_attempts`` runs before every attempt. ``after_attempts`` runs after
  each rejected attempt, including the terminal one. Each receives the current
  attempt number. Use separate ``Retrying`` instances for work in separate
  threads.
* Exhaustion raises the original exception by default, or ``RetryError`` if
  ``wrap_exception=True``. Exhaustion on a rejected return value always raises
  ``RetryError``. Use ``error.last_attempt`` to retrieve the attempt number
  and its stored value or exception information.
* Compare policies using ``==`` or ``equivalent_to()``. The comparison uses
  active built-in strategy settings and compares custom callables by identity.

Run ``python example_retrying.py`` for a decorator and a direct-call example.
Run ``python setup.py verify`` for the deterministic regression suite.
