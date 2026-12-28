Retrying
========

Retrying is a general-purpose Python library for adding retry behavior to
ordinary functions.  It supports the ``@retry`` decorator and direct use of
the ``Retrying`` class, configurable stop conditions, several waiting
strategies, exception filtering, result filtering and lifecycle callbacks.

Installation
------------

Install the project from this directory:

.. code-block:: console

   python -m pip install .

The only runtime dependency is ``six>=1.7.0``.

Quick start
-----------

.. code-block:: python

   from retrying import retry

   @retry(stop_max_attempt_number=3, wait_fixed=1000)
   def unreliable_operation():
       # Retry up to three attempts in total, waiting one second between
       # attempts.
       return do_something()

A bare decorator uses the library defaults:

.. code-block:: python

   @retry
   def keep_trying():
       return do_something()

With no stop condition configured, retries continue indefinitely.  Set a stop
condition such as ``stop_max_attempt_number`` or ``stop_max_delay`` when an
operation should eventually give up.

Using the ``Retrying`` class
----------------------------

.. code-block:: python

   from retrying import Retrying

   result = Retrying(
       stop_max_attempt_number=5,
       wait_exponential_multiplier=100,
       wait_exponential_max=10000,
   ).call(unreliable_operation)

Stop conditions
---------------

* ``stop_max_attempt_number``: stop after a maximum number of attempts.
* ``stop_max_delay``: stop after a maximum elapsed delay in milliseconds.
* ``stop_func``: a callable receiving ``(attempt_number, delay_ms)``.
* ``stop``: the name of a method on ``Retrying`` to use as the stop function.

Waiting strategies
------------------

* ``wait_fixed``: a fixed delay in milliseconds.
* ``wait_random_min`` / ``wait_random_max``: a random delay range.
* ``wait_incrementing_start`` / ``wait_incrementing_increment`` /
  ``wait_incrementing_max``: an increasing delay.
* ``wait_exponential_multiplier`` / ``wait_exponential_max``: exponential
  backoff.
* ``wait_func``: a custom callable receiving
  ``(attempt_number, delay_ms)`` and returning milliseconds.
* ``wait_jitter_max``: add up to this many milliseconds of random jitter.

If more than one built-in waiting strategy is configured, the largest delay
returned by the selected strategies is used.

Exception and result filtering
------------------------------

.. code-block:: python

   from retrying import _retry_if_exception_of_type, retry

   @retry(
       retry_on_exception=_retry_if_exception_of_type((IOError, ValueError)),
       wrap_exception=True,
       stop_max_attempt_number=3,
   )
   def process_file():
       return read_file()

``retry_on_result`` accepts a predicate.  Returning a truthy value asks for
another attempt:

.. code-block:: python

   @retry(retry_on_result=lambda result: result is None,
          stop_max_attempt_number=5)
   def fetch():
       return possibly_missing_value()

When all attempts fail with an exception, ``RetryError`` is raised.  Its
``last_attempt`` attribute is the final ``Attempt`` object.  Use
``wrap_exception=True`` to wrap the original exception even when the retry
decision itself does not trigger another attempt.

Callbacks
---------

``before_attempts`` and ``after_attempts`` are optional callables.  Each
receives the one-based attempt number.

.. code-block:: python

   @retry(stop_max_attempt_number=3, before_attempts=print,
          after_attempts=print)
   def work():
       pass

Attempts
--------

``Attempt`` represents one invocation.  ``Attempt.get()`` returns a successful
value or re-raises an exception; ``Attempt.get(wrap_exception=True)`` raises
``RetryError`` for an exception attempt.

Verification
------------

Run the smoke test provided by the setup script:

.. code-block:: console

   python setup.py verify

Run the test suite with:

.. code-block:: console

   python -m pytest

License
-------

This project is distributed under the Apache License, Version 2.0.  See
``LICENSE`` for the full text.
