Retrying
========

Retrying is a general-purpose retry library for Python.  It can add retry
behavior to any callable and provides configurable stop conditions, wait
strategies, exception filtering, result validation, and lifecycle callbacks.

Installation
------------

Install from the project directory::

    pip install .

The runtime dependency is ``six>=1.7.0``.

Quick start
-----------

Use ``retry`` as a bare decorator::

    from retrying import retry

    @retry
    def unreliable_function():
        return "success"

Or configure the retry policy::

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def unreliable_function():
        return "success"

Both forms accept the same target function and use :class:`Retrying` to
execute it.  The configured example tries at most three times and waits one
second between failed attempts.

Direct use
----------

The :class:`Retrying` class can be used without the decorator::

    from retrying import Retrying

    retrying = Retrying(
        stop_max_attempt_number=5,
        wait_exponential_multiplier=100,
        wait_exponential_max=10000,
    )
    result = retrying.call(unreliable_function)

Stop conditions
---------------

* ``stop_max_attempt_number``: maximum number of attempts.
* ``stop_max_delay``: maximum elapsed time in milliseconds.
* ``stop_func``: a callable receiving ``(attempt_number, delay_ms)`` and
  returning true when retrying should stop.
* ``stop``: name of a ``Retrying`` method to use as the stop condition.

When no explicit stop setting is supplied, a retry policy does not impose a
default stop condition.  A decorator normally supplies one explicitly.

Wait strategies
---------------

* ``wait_fixed``: fixed milliseconds between attempts.
* ``wait_random_min`` / ``wait_random_max``: random milliseconds in an
  inclusive range.
* ``wait_incrementing_start`` / ``wait_incrementing_increment`` /
  ``wait_incrementing_max``: linearly increasing wait.
* ``wait_exponential_multiplier`` / ``wait_exponential_max``: exponential
  backoff, capped at the maximum.
* ``wait_jitter_max``: add a random ``0..wait_jitter_max`` milliseconds to the
  selected wait.
* ``wait_func``: custom callable receiving ``(attempt_number, delay_ms)``.
* ``wait``: name of a ``Retrying`` method to use as the wait strategy.

Exception and result handling
-----------------------------

Retry only selected exception types::

    from retrying import retry, _retry_if_exception_of_type

    @retry(retry_on_exception=_retry_if_exception_of_type(IOError))
    def file_operation():
        pass

A tuple of exception types is also accepted::

    @retry(retry_on_exception=(IOError, ValueError))
    def operation():
        pass

Use ``retry_on_result`` to retry based on a return value::

    def retry_if_none(result):
        return result is None

    @retry(retry_on_result=retry_if_none)
    def api_call():
        return None

Set ``wrap_exception=True`` to raise :class:`RetryError` containing the last
attempt instead of re-raising the final original exception.

Callbacks
---------

``before_attempts`` is called before every call to the target function, and
``after_attempts`` is called after every attempt, including successful and
non-retryable attempts. Both receive the current attempt number::

    @retry(
        stop_max_attempt_number=3,
        before_attempts=lambda number: print("starting", number),
        after_attempts=lambda number: print("finished", number),
    )
    def unreliable_function():
        pass

Exceptions raised by a callback propagate to the caller.

Configuration comparison
------------------------

Retry policies compare structurally using their effective stop conditions,
wait strategies, retry filters, wrapping setting, jitter, and callbacks::

    from retrying import Retrying, equivalent

    first = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    second = Retrying(stop_max_attempt_number=3, wait_fixed=1000)

    assert first == second
    assert first.equivalent(second)
    assert equivalent(first, second)

Named built-in strategies normalize to their keyword-configured equivalents,
so ``wait="fixed_sleep", wait_fixed=1000`` is equivalent to
``wait_fixed=1000``. Custom callbacks are compared by callable equality.

Install-time verification
-------------------------

The packaging hook can exercise the public functional surface after
installation::

    python setup.py verify

Public API
----------

The following names are importable directly from ``retrying``::

    from retrying import retry, Retrying, RetryError, Attempt, equivalent

``_retry_if_exception_of_type`` and ``__version__`` are also available.

License
-------

Apache License 2.0.  See ``LICENSE`` and ``NOTICE``.
