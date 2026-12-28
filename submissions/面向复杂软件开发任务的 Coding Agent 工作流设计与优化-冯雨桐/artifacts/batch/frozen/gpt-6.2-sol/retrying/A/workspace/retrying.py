"""Retry synchronous function calls with configurable stop and wait policies."""

import math
import random
import sys
import time
import traceback
from dataclasses import dataclass
from functools import wraps

from six import reraise

__version__ = "1.0.0"
__all__ = ["retry", "Retrying", "RetryError", "Attempt", "MAX_WAIT", "__version__"]

MAX_WAIT = 2**30 - 1


def retry(*dargs, **dkw):
    """Decorate a function with retry behavior, with or without arguments."""
    if len(dargs) == 1 and callable(dargs[0]) and not dkw:
        return retry()(dargs[0])

    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            return Retrying(*dargs, **dkw).call(fn, *args, **kwargs)

        return wrapped

    return decorate


class Attempt:
    """Store a return value or an exception info tuple from a single call."""

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        """Return the value or raise the saved exception with its traceback."""
        if not self.has_exception:
            return self.value
        if wrap_exception:
            raise RetryError(self) from self.value[1]
        reraise(*self.value)

    def __repr__(self):
        if self.has_exception:
            return "Attempts: {0}, Error:\n{1}".format(
                self.attempt_number, "".join(traceback.format_tb(self.value[2]))
            )
        return "Attempts: {0}, Value: {1}".format(self.attempt_number, self.value)


class RetryError(Exception):
    """Encapsulate the last attempt when a retry operation fails."""

    def __init__(self, last_attempt):
        super().__init__(last_attempt)
        self.last_attempt = last_attempt

    def __str__(self):
        return "RetryError[{0}]".format(self.last_attempt)


@dataclass(frozen=True)
class _ExceptionTypeFilter:
    types: tuple

    def __call__(self, exception):
        return isinstance(exception, self.types)


def _retry_if_exception_of_type(retryable_types):
    """Return a predicate matching an exception class or tuple of classes."""
    if not isinstance(retryable_types, tuple):
        retryable_types = (retryable_types,)
    return _ExceptionTypeFilter(retryable_types)


def _longest_wait(waits):
    return max(0, max(waits, default=0))


class Retrying:
    """Apply retry policies to calls. All durations are in milliseconds.

    Stop and wait callbacks receive the latest attempt number (starting at 1)
    and the elapsed milliseconds. A custom callback overrides a named policy.
    Without either override, explicit stop limits are combined with ``any``
    and the longest applicable wait is used.
    """

    def __init__(self,
                 stop=None, wait=None,
                 stop_max_attempt_number=None,
                 stop_max_delay=None,
                 wait_fixed=None,
                 wait_random_min=None, wait_random_max=None,
                 wait_incrementing_start=None, wait_incrementing_increment=None,
                 wait_incrementing_max=None,
                 wait_exponential_multiplier=None, wait_exponential_max=None,
                 retry_on_exception=None,
                 retry_on_result=None,
                 wrap_exception=False,
                 stop_func=None,
                 wait_func=None,
                 wait_jitter_max=None,
                 before_attempts=None,
                 after_attempts=None):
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

        stop_options = {
            "stop_after_attempt": (stop_max_attempt_number is not None, (self._stop_max_attempt_number,)),
            "stop_after_delay": (stop_max_delay is not None, (self._stop_max_delay,)),
        }
        self.stop, self._stop_configuration = self._select_strategy(
            stop, stop_func, stop_options, any
        )

        wait_options = {
            "fixed_sleep": (wait_fixed is not None, (self._wait_fixed,)),
            "random_sleep": (
                wait_random_min is not None or wait_random_max is not None,
                (self._wait_random_min, self._wait_random_max),
            ),
            "incrementing_sleep": (
                wait_incrementing_start is not None or wait_incrementing_increment is not None,
                (self._wait_incrementing_start, self._wait_incrementing_increment, self._wait_incrementing_max),
            ),
            "exponential_sleep": (
                wait_exponential_multiplier is not None or wait_exponential_max is not None,
                (self._wait_exponential_multiplier, self._wait_exponential_max),
            ),
        }
        self.wait, self._wait_configuration = self._select_strategy(
            wait, wait_func, wait_options, _longest_wait, neutral="no_sleep"
        )

        if retry_on_exception is None:
            retry_on_exception = self.always_reject
        elif isinstance(retry_on_exception, tuple) or (
            isinstance(retry_on_exception, type) and issubclass(retry_on_exception, BaseException)
        ):
            retry_on_exception = _retry_if_exception_of_type(retry_on_exception)
        self._retry_on_exception = retry_on_exception
        self._retry_on_result = self.never_reject if retry_on_result is None else retry_on_result
        self._wrap_exception = wrap_exception

    def _select_strategy(self, name, custom, options, combine, neutral=None):
        """Resolve a policy and record the constructor options it uses."""
        if custom is not None:
            return custom, custom
        if name is not None:
            strategy = getattr(self, name)
            if name == neutral:
                return strategy, ()
            if name in options:
                return strategy, ((name, options[name][1]),)
            return strategy, strategy

        active = tuple((key, settings) for key, (enabled, settings) in options.items() if enabled)
        methods = tuple(getattr(self, key) for key, _ in active)

        def combined(attempt_number, delay):
            return combine(method(attempt_number, delay) for method in methods)

        return combined, active

    def __eq__(self, other):
        """Compare the active policies, filters, wrapping, jitter, and hooks."""
        if type(self) is not type(other):
            return NotImplemented
        return self._configuration() == other._configuration()

    def _configuration(self):
        return (
            self._stop_configuration, self._wait_configuration,
            self._retry_on_exception, self._retry_on_result,
            self._wrap_exception, self._wait_jitter_max,
            self._before_attempts, self._after_attempts,
        )

    def stop_after_attempt(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop when the latest attempt number reaches the configured limit."""
        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop when elapsed milliseconds reach the configured limit."""
        return delay_since_first_attempt_ms >= self._stop_max_delay

    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        """Return a wait of zero milliseconds."""
        return 0

    def fixed_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return the configured constant wait in milliseconds."""
        return self._wait_fixed

    def random_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return a random integer wait in the inclusive configured range."""
        return random.randint(self._wait_random_min, self._wait_random_max)

    def incrementing_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return a capped wait that starts at the configured initial delay."""
        wait = self._wait_incrementing_start + (
            (previous_attempt_number - 1) * self._wait_incrementing_increment
        )
        return max(0, min(wait, self._wait_incrementing_max))

    def exponential_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return the multiplier times 2**attempt_number, up to the cap."""
        multiplier = self._wait_exponential_multiplier
        maximum = self._wait_exponential_max
        if multiplier <= 0 or maximum <= 0:
            return 0
        if isinstance(multiplier, int) and isinstance(maximum, int):
            if previous_attempt_number >= (maximum // multiplier).bit_length():
                return maximum
            return multiplier * 2**previous_attempt_number
        try:
            return min(maximum, math.ldexp(multiplier, previous_attempt_number))
        except OverflowError:
            return maximum

    @staticmethod
    def never_reject(result):
        """Accept an outcome unconditionally."""
        return False

    @staticmethod
    def always_reject(result):
        """Reject an outcome unconditionally."""
        return True

    def should_reject(self, attempt):
        """Select the appropriate predicate and test the attempt outcome."""
        if attempt.has_exception:
            return self._retry_on_exception(attempt.value[1])
        return self._retry_on_result(attempt.value)

    def call(self, fn, /, *args, **kwargs):
        """Call fn until an attempt is accepted or a stop condition is met."""
        start = time.monotonic()
        attempt_number = 1
        while True:
            if self._before_attempts is not None:
                self._before_attempts(attempt_number)
            try:
                result = fn(*args, **kwargs)
            except Exception:
                attempt = Attempt(sys.exc_info(), attempt_number, True)
            else:
                attempt = Attempt(result, attempt_number, False)

            if self._after_attempts is not None:
                self._after_attempts(attempt_number)
            if not self.should_reject(attempt):
                return attempt.get(self._wrap_exception)

            elapsed_ms = (time.monotonic() - start) * 1000
            if self.stop(attempt_number, elapsed_ms):
                if attempt.has_exception:
                    attempt.get(self._wrap_exception)
                raise RetryError(attempt)

            wait_ms = self.wait(attempt_number, elapsed_ms)
            if self._wait_jitter_max > 0:
                wait_ms += random.random() * self._wait_jitter_max
            if wait_ms:
                time.sleep(wait_ms / 1000.0)
            attempt_number += 1
