Retrying
========

A general purpose retry library. Times are in milliseconds.

Install::

    pip install .

Usage::

    from retrying import retry, Retrying, RetryError

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def flaky():
        ...

    # retry only on IOError, wrap the final failure in RetryError
    from retrying import _retry_if_exception_of_type
    @retry(retry_on_exception=_retry_if_exception_of_type(IOError),
           wrap_exception=True)
    def read(): ...

    # retry while the result is None
    @retry(retry_on_result=lambda r: r is None)
    def poll(): ...

    result = Retrying(stop_max_attempt_number=5, wait_exponential_multiplier=100).call(fn)

Options: ``stop_max_attempt_number``, ``stop_max_delay``, ``stop_func``,
``wait_fixed``, ``wait_random_min/max``, ``wait_incrementing_start/increment/max``,
``wait_exponential_multiplier/max``, ``wait_jitter_max``, ``wait_func``,
``retry_on_exception``, ``retry_on_result``, ``wrap_exception``,
``before_attempts``, ``after_attempts``.
