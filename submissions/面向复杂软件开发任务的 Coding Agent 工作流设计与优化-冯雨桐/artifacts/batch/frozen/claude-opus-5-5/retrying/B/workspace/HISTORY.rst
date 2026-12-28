.. :changelog:

History
-------

1.3.4
+++++
- ``before_attempts`` and ``after_attempts`` callbacks
- ``wait_jitter_max`` adds random jitter to any wait strategy
- ``wait_incrementing_max`` caps incrementing waits
- ``retry_on_exception`` accepts a tuple of exception types
- Packaged as a single ``retrying`` module requiring ``six>=1.7.0``

1.3.0
+++++
- Exceptions raised on the final attempt propagate unwrapped by default;
  use ``wrap_exception=True`` to get a ``RetryError``

1.2.0
+++++
- Custom ``stop_func`` and ``wait_func`` support
- Exponential backoff with ``wait_exponential_multiplier`` and ``wait_exponential_max``

1.0.0
+++++
- First stable release: ``@retry`` decorator, ``Retrying``, ``Attempt`` and ``RetryError``
