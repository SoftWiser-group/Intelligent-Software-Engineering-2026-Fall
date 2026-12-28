Retrying
========

Retrying adds configurable retries to synchronous Python calls. Install the
project with ``python -m pip install .``. For an offline install with
setuptools, wheel and six already available, run
``python -m pip install --no-index --no-build-isolation .``.

Decorator example
-----------------

The first read raises an ``IOError``. The decorator retries the read and
returns its value on the second attempt.

>>> from retrying import retry, Retrying, RetryError
>>> readings = iter([IOError('busy'), 12])
>>> @retry(stop_max_attempt_number=3, retry_on_exception=IOError)
... def read(scale=1):
...     reading = next(readings)
...     if isinstance(reading, Exception):
...         raise reading
...     return reading * scale
>>> read(scale=2)
24

Direct calls
------------

A result predicate can request another attempt even when a call succeeds.
Both interfaces pass the target's arguments through on every attempt.

>>> policy = Retrying(stop_max_attempt_number=3, retry_on_result=lambda value: value is None)
>>> policy.call(next, iter([None, 'ready']))
'ready'
>>> try:
...     policy.call(lambda: None)
... except RetryError as error:
...     print(error.last_attempt)
Attempts: 3, Value: None

Policy behavior
---------------

* ``@retry`` and ``@retry()`` retry exceptions indefinitely with a zero delay
  and accept all returned values. Set a stop condition to bound retries.
* Stops are checked after each rejected attempt. The first attempt counts
  toward ``stop_max_attempt_number``. ``stop_max_delay`` measures elapsed
  milliseconds from the start of the call, including time in the target.
* Wait settings are in milliseconds. The longest active wait wins, then
  jitter is added. ``@retry(stop_max_attempt_number=3, wait_fixed=1000)``
  permits three calls with a one-second sleep between them.
* ``stop_func`` and ``wait_func`` take the completed attempt number and elapsed
  milliseconds. They override named strategies, which in turn override
  combined settings. Use ``==`` to compare policies and their active settings.
* ``retry_on_exception`` accepts an exception class, a tuple of classes, or
  a predicate. By default, a terminal exception propagates with its traceback.
  With ``wrap_exception=True``, ``RetryError.last_attempt`` retains the
  exception triple. Exhausting retries on a returned value raises ``RetryError``.
* ``before_attempts`` and ``after_attempts`` each receive the one-based attempt
  number, including on the attempt that succeeds.

Run ``python -m unittest -v test_retrying`` to exercise the policies, execution
loop, examples, and offline package installation.
