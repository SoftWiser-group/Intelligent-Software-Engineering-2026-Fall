.. :changelog:

History
-------

1.3.4
+++++
- Add ``before_attempts`` and ``after_attempts`` callbacks
- Add ``wait_incrementing_max`` cap for incrementing waits
- Accept a tuple of exception types for ``retry_on_exception``

1.3.0
+++++
- Add ``wait_jitter_max`` for random jitter on top of the computed wait

1.2.0
+++++
- Add ``wrap_exception`` to raise ``RetryError`` wrapping the last attempt

1.0.0
+++++
- Initial release: ``@retry`` decorator, stop conditions and wait strategies
