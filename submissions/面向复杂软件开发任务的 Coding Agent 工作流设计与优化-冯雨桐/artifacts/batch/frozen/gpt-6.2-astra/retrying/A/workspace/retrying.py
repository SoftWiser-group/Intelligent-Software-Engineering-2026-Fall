"""Retry synchronous Python calls using configurable stop, wait and rejection rules."""

import random
import sys
import time
import traceback
from dataclasses import dataclass
from functools import wraps
from itertools import count


__version__ = "1.0.0"
__all__ = ["retry", "Retrying", "RetryError", "Attempt", "MAX_WAIT", "__version__"]
MAX_WAIT = (1 << 30) - 1  # milliseconds


class RetryError(Exception):
    """Expose the final Attempt after exhaustion or exception wrapping."""

    def __init__(self, last_attempt):
        super().__init__(last_attempt)
        self.last_attempt = last_attempt

    def __str__(self):
        return f"RetryError[{self.last_attempt}]"


class Attempt:
    """Store a returned value or a sys.exc_info() triple and a one-based count."""

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        """Return the value, re-raise the original error, or raise a chained RetryError."""
        if not self.has_exception:
            return self.value
        _, error, tb = self.value
        if wrap_exception:
            raise RetryError(self) from error
        raise error.with_traceback(tb)

    def __repr__(self):
        if self.has_exception:
            frames = "".join(traceback.format_tb(self.value[2]))
            return f"Attempts: {self.attempt_number}, Error:\n{frames}"
        return f"Attempts: {self.attempt_number}, Value: {self.value}"


@dataclass(frozen=True)
class _ExceptionFilter:
    types: tuple

    def __call__(self, exception):
        return isinstance(exception, self.types)


def _retry_if_exception_of_type(retryable_types):
    """Build a predicate accepting an exception class or tuple of classes."""
    if not isinstance(retryable_types, tuple):
        retryable_types = (retryable_types,)
    return _ExceptionFilter(retryable_types)


class Retrying:
    """Configure a retry policy. All delays and strategy outputs are milliseconds."""

    def __init__(self, stop=None, wait=None, stop_max_attempt_number=None,
                 stop_max_delay=None, wait_fixed=None, wait_random_min=None,
                 wait_random_max=None, wait_incrementing_start=None,
                 wait_incrementing_increment=None, wait_incrementing_max=None,
                 wait_exponential_multiplier=None, wait_exponential_max=None,
                 retry_on_exception=None, retry_on_result=None, wrap_exception=False,
                 stop_func=None, wait_func=None, wait_jitter_max=None,
                 before_attempts=None, after_attempts=None):
        self._stop_max_attempt_number = 5 if stop_max_attempt_number is None else stop_max_attempt_number
        self._stop_max_delay = 100 if stop_max_delay is None else stop_max_delay
        self._wait_fixed = 1000 if wait_fixed is None else wait_fixed
        self._wait_random_min = 0 if wait_random_min is None else wait_random_min
        self._wait_random_max = 1000 if wait_random_max is None else wait_random_max
        self._wait_incrementing_start = 0 if wait_incrementing_start is None else wait_incrementing_start
        self._wait_incrementing_increment = 100 if wait_incrementing_increment is None else wait_incrementing_increment
        self._wait_incrementing_max = MAX_WAIT if wait_incrementing_max is None else wait_incrementing_max
        self._wait_exponential_multiplier = 1 if wait_exponential_multiplier is None else wait_exponential_multiplier
        self._wait_exponential_max = MAX_WAIT if wait_exponential_max is None else wait_exponential_max
        self._wait_jitter_max = 0 if wait_jitter_max is None else wait_jitter_max
        self._before_attempts = before_attempts
        self._after_attempts = after_attempts
        self._wrap_exception = wrap_exception

        stops = []
        if stop_max_attempt_number is not None:
            stops.append("stop_after_attempt")
        if stop_max_delay is not None:
            stops.append("stop_after_delay")
        waits = []
        if wait_fixed is not None:
            waits.append("fixed_sleep")
        if wait_random_min is not None or wait_random_max is not None:
            waits.append("random_sleep")
        if wait_incrementing_start is not None or wait_incrementing_increment is not None:
            waits.append("incrementing_sleep")
        if wait_exponential_multiplier is not None or wait_exponential_max is not None:
            waits.append("exponential_sleep")

        self.stop, self._stop_selection = self._select(stop_func, stop, stops, self._any_stop)
        self.wait, self._wait_selection = self._select(wait_func, wait, waits, self._longest_wait)

        if retry_on_exception is None:
            retry_on_exception = self.always_reject
        elif isinstance(retry_on_exception, tuple) or (
            isinstance(retry_on_exception, type) and issubclass(retry_on_exception, BaseException)
        ):
            retry_on_exception = _retry_if_exception_of_type(retry_on_exception)
        self._retry_on_exception = retry_on_exception
        self._retry_on_result = self.never_reject if retry_on_result is None else retry_on_result

    def _select(self, custom, name, active, combine):
        if custom is not None:
            return custom, custom
        if name is not None:
            return getattr(self, name), (name,)
        methods = tuple(getattr(self, item) for item in active)
        return lambda n, ms: combine(methods, n, ms), tuple(active)

    @staticmethod
    def _any_stop(methods, n, ms):
        return any(method(n, ms) for method in methods)

    @staticmethod
    def _longest_wait(methods, n, ms):
        return max(0, max((method(n, ms) for method in methods), default=0))

    def __eq__(self, other):
        """Compare configured settings, strategy selections, predicates and hooks."""
        if type(self) is not type(other):
            return NotImplemented
        # The generated dispatch functions capture this instance. Compare their
        # selections instead so independently constructed policies can be equal.
        return all(value == vars(other)[key] for key, value in vars(self).items()
                   if key.startswith("_"))

    def stop_after_attempt(self, previous_attempt_number, delay_since_first_attempt_ms):
        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(self, previous_attempt_number, delay_since_first_attempt_ms):
        return delay_since_first_attempt_ms >= self._stop_max_delay

    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        return 0

    def fixed_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        return self._wait_fixed

    def random_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        return random.randint(self._wait_random_min, self._wait_random_max)

    def incrementing_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        delay = self._wait_incrementing_start + (previous_attempt_number - 1) * self._wait_incrementing_increment
        return max(0, min(delay, self._wait_incrementing_max))

    def exponential_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        multiplier = self._wait_exponential_multiplier
        cap = self._wait_exponential_max
        if multiplier <= 0 or cap <= 0:
            return 0
        # Saturate integer backoffs before constructing a potentially huge power.
        if isinstance(multiplier, int) and isinstance(cap, int) and previous_attempt_number >= cap.bit_length():
            return cap
        return min(cap, multiplier * 2 ** previous_attempt_number)

    @staticmethod
    def never_reject(result):
        return False

    @staticmethod
    def always_reject(result):
        return True

    def should_reject(self, attempt):
        """Check the exception instance or return value with the relevant predicate."""
        if attempt.has_exception:
            return bool(self._retry_on_exception(attempt.value[1]))
        return bool(self._retry_on_result(attempt.value))

    def call(self, fn, *args, **kwargs):
        """Invoke fn until accepted or stopped. Hooks receive the one-based attempt number."""
        start = time.monotonic_ns()
        for number in count(1):
            if self._before_attempts is not None:
                self._before_attempts(number)
            try:
                result = fn(*args, **kwargs)
            except Exception:
                attempt = Attempt(sys.exc_info(), number, True)
            else:
                attempt = Attempt(result, number, False)
            if self._after_attempts is not None:
                self._after_attempts(number)
            if not self.should_reject(attempt):
                return attempt.get(self._wrap_exception)

            elapsed_ms = (time.monotonic_ns() - start) // 1_000_000
            if self.stop(number, elapsed_ms):
                if attempt.has_exception:
                    return attempt.get(self._wrap_exception)
                raise RetryError(attempt)

            delay = self.wait(number, elapsed_ms)
            if self._wait_jitter_max > 0:
                delay += random.uniform(0, self._wait_jitter_max)
            time.sleep(delay / 1000.0)


def retry(*dargs, **dkw):
    """Decorate a function with @retry or @retry(*args, **settings)."""
    def decorate(fn, args):
        @wraps(fn)
        def wrapped(*call_args, **call_kwargs):
            return Retrying(*args, **dkw).call(fn, *call_args, **call_kwargs)
        return wrapped

    if len(dargs) == 1 and callable(dargs[0]):
        return decorate(dargs[0], ())
    return lambda fn: decorate(fn, dargs)
