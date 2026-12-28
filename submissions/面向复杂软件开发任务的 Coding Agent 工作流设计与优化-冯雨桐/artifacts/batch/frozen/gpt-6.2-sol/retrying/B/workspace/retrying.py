"""Configurable retries for synchronous Python functions."""

import random
import sys
import time
import traceback
from functools import wraps
from types import MethodType


__version__ = "1.0.0"
__all__ = ["Attempt", "RetryError", "Retrying", "retry", "__version__"]

MAX_WAIT = 2**30 - 1


def retry(*dargs, **dkw):
    """Retry a function with ``@retry`` or ``@retry(...)``."""
    def decorate(fn, retry_args, retry_kwargs):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            return Retrying(*retry_args, **retry_kwargs).call(fn, *args, **kwargs)

        return wrapped

    if len(dargs) == 1 and callable(dargs[0]) and not dkw:
        return decorate(dargs[0], (), {})

    def decorator(fn):
        return decorate(fn, dargs, dkw)

    return decorator


class RetryError(Exception):
    """A failure that retains the final attempt."""

    def __init__(self, last_attempt):
        super().__init__(last_attempt)
        self.last_attempt = last_attempt

    def __str__(self):
        return "RetryError[{0}]".format(self.last_attempt)


class Attempt:
    """A return value or an exception information tuple from a single call."""

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        """Return the value or raise the stored exception with its traceback."""
        if not self.has_exception:
            return self.value

        _, exception, original_traceback = self.value
        if wrap_exception:
            raise RetryError(self) from exception
        raise exception.with_traceback(original_traceback)

    def __repr__(self):
        if self.has_exception:
            return "Attempts: {0}, Error:\n{1}".format(
                self.attempt_number, "".join(traceback.format_tb(self.value[2]))
            )
        return "Attempts: {0}, Value: {1}".format(self.attempt_number, self.value)


class _ExceptionTypePredicate:
    def __init__(self, retryable_types):
        self.types = retryable_types

    def __call__(self, exception):
        return isinstance(exception, self.types)

    def configuration_key(self):
        def type_ids(types):
            if isinstance(types, tuple):
                for item in types:
                    yield from type_ids(item)
            else:
                yield id(types)

        return "exception_types", frozenset(type_ids(self.types))


def _retry_if_exception_of_type(retryable_types):
    """Return a predicate matching an exception type or tuple of types."""
    return _ExceptionTypePredicate(retryable_types)


class Retrying:
    """Configure stop conditions, waits, and outcome predicates for calls.

    Stop and wait strategies receive the last attempt number and elapsed
    milliseconds. Stop strategies return a truth value, while wait strategies
    return a duration in milliseconds. Predicates return true to retry.
    """

    def __init__(
        self,
        stop=None,
        wait=None,
        stop_max_attempt_number=None,
        stop_max_delay=None,
        wait_fixed=None,
        wait_random_min=None,
        wait_random_max=None,
        wait_incrementing_start=None,
        wait_incrementing_increment=None,
        wait_incrementing_max=None,
        wait_exponential_multiplier=None,
        wait_exponential_max=None,
        retry_on_exception=None,
        retry_on_result=None,
        wrap_exception=False,
        stop_func=None,
        wait_func=None,
        wait_jitter_max=None,
        before_attempts=None,
        after_attempts=None,
    ):
        self._stop_max_attempt_number = (
            5 if stop_max_attempt_number is None else stop_max_attempt_number
        )
        self._stop_max_delay = 100 if stop_max_delay is None else stop_max_delay
        self._wait_fixed = 1000 if wait_fixed is None else wait_fixed
        self._wait_random_min = 0 if wait_random_min is None else wait_random_min
        self._wait_random_max = 1000 if wait_random_max is None else wait_random_max
        self._wait_incrementing_start = (
            0 if wait_incrementing_start is None else wait_incrementing_start
        )
        self._wait_incrementing_increment = (
            100 if wait_incrementing_increment is None else wait_incrementing_increment
        )
        self._wait_incrementing_max = (
            MAX_WAIT if wait_incrementing_max is None else wait_incrementing_max
        )
        self._wait_exponential_multiplier = (
            1 if wait_exponential_multiplier is None else wait_exponential_multiplier
        )
        self._wait_exponential_max = (
            MAX_WAIT if wait_exponential_max is None else wait_exponential_max
        )

        if stop_func is not None:
            self.stop = stop_func
        elif stop is not None:
            self.stop = getattr(self, stop)
        else:
            stop_funcs = []
            if stop_max_attempt_number is not None:
                stop_funcs.append(self.stop_after_attempt)
            if stop_max_delay is not None:
                stop_funcs.append(self.stop_after_delay)

            self._stop_funcs = tuple(stop_funcs)
            self.stop = self._stop_when_any_matches

        if wait_func is not None:
            self.wait = wait_func
        elif wait is not None:
            self.wait = getattr(self, wait)
        else:
            wait_funcs = [self.no_sleep]
            if wait_fixed is not None:
                wait_funcs.append(self.fixed_sleep)
            if wait_random_min is not None or wait_random_max is not None:
                wait_funcs.append(self.random_sleep)
            if wait_incrementing_start is not None or wait_incrementing_increment is not None:
                wait_funcs.append(self.incrementing_sleep)
            if wait_exponential_multiplier is not None or wait_exponential_max is not None:
                wait_funcs.append(self.exponential_sleep)

            self._wait_funcs = tuple(wait_funcs)
            self.wait = self._wait_for_longest

        if retry_on_exception is None:
            retry_on_exception = self.always_reject
        elif isinstance(retry_on_exception, tuple):
            retry_on_exception = _retry_if_exception_of_type(retry_on_exception)
        self._retry_on_exception = retry_on_exception
        self._retry_on_result = (
            self.never_reject if retry_on_result is None else retry_on_result
        )
        self._wrap_exception = wrap_exception
        self._wait_jitter_max = 0 if wait_jitter_max is None else wait_jitter_max
        self._before_attempts = before_attempts
        self._after_attempts = after_attempts

    def _stop_when_any_matches(self, attempts, delay):
        return any(func(attempts, delay) for func in self._stop_funcs)

    def _wait_for_longest(self, attempts, delay):
        return max(func(attempts, delay) for func in self._wait_funcs)

    def _uses_method(self, callback, method):
        return (
            isinstance(callback, MethodType)
            and callback.__self__ is self
            and callback.__func__ is method
        )

    def _strategy_key(self, callback):
        if callback is Retrying.no_sleep:
            return ("zero",)
        if self._uses_method(callback, Retrying.stop_after_attempt):
            return "attempts", self._stop_max_attempt_number
        if self._uses_method(callback, Retrying.stop_after_delay):
            return "delay", self._stop_max_delay
        if self._uses_method(callback, Retrying.fixed_sleep):
            return ("fixed", self._wait_fixed) if self._wait_fixed else ("zero",)
        if self._uses_method(callback, Retrying.random_sleep):
            return "random", self._wait_random_min, self._wait_random_max
        if self._uses_method(callback, Retrying.incrementing_sleep):
            return (
                "incrementing", self._wait_incrementing_start,
                self._wait_incrementing_increment, self._wait_incrementing_max,
            )
        if self._uses_method(callback, Retrying.exponential_sleep):
            if self._wait_exponential_multiplier == 0:
                return ("zero",)
            return "exponential", self._wait_exponential_multiplier, self._wait_exponential_max
        return "custom", id(callback)

    def _wait_key(self):
        if self._uses_method(self.wait, Retrying._wait_for_longest):
            keys = tuple(self._strategy_key(func) for func in self._wait_funcs)
        else:
            keys = (self._strategy_key(self.wait),)

        zero = ("zero",)
        if zero not in keys:
            return keys
        nonzero = tuple(key for key in keys if key != zero)
        # A zero baseline only changes the maximum if every wait could be negative.
        if nonzero and all(
            key[0] == "custom" or (key[0] in ("fixed", "random") and key[1] < 0)
            for key in nonzero
        ):
            return (zero,) + nonzero
        return nonzero

    @staticmethod
    def _predicate_key(predicate):
        if isinstance(predicate, _ExceptionTypePredicate):
            return predicate.configuration_key()
        return "callable", id(predicate)

    def _configuration_key(self):
        if self._uses_method(self.stop, Retrying._stop_when_any_matches):
            stop_funcs = self._stop_funcs
        else:
            stop_funcs = (self.stop,)
        return (
            tuple(self._strategy_key(func) for func in stop_funcs),
            self._wait_key(),
            max(0, self._wait_jitter_max),
            self._predicate_key(self._retry_on_exception),
            self._predicate_key(self._retry_on_result),
            bool(self._wrap_exception),
            id(self._before_attempts),
            id(self._after_attempts),
        )

    def __eq__(self, other):
        if type(self) is not type(other):
            return NotImplemented
        return self._configuration_key() == other._configuration_key()

    def equivalent_to(self, other):
        """Compare active settings and compare user callbacks by identity."""
        return type(self) is type(other) and self == other

    def stop_after_attempt(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop once the configured number of attempts has been made."""
        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop once the configured elapsed time has been reached."""
        return delay_since_first_attempt_ms >= self._stop_max_delay

    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        """Return zero milliseconds."""
        return 0

    def fixed_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return the same wait duration after every attempt."""
        return self._wait_fixed

    def random_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return a random integer duration within the inclusive bounds."""
        return random.randint(self._wait_random_min, self._wait_random_max)

    def incrementing_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return the capped linear wait, beginning at the configured start."""
        duration = self._wait_incrementing_start + (
            self._wait_incrementing_increment * (previous_attempt_number - 1)
        )
        return max(0, min(duration, self._wait_incrementing_max))

    def exponential_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return the capped wait, doubling the multiplier on attempt one."""
        duration = self._wait_exponential_multiplier * 2**previous_attempt_number
        return max(0, min(duration, self._wait_exponential_max))

    @staticmethod
    def never_reject(result):
        """Accept any outcome passed to this predicate."""
        return False

    @staticmethod
    def always_reject(result):
        """Reject any outcome passed to this predicate."""
        return True

    def should_reject(self, attempt):
        """Evaluate the appropriate predicate for an attempt's outcome."""
        if attempt.has_exception:
            return self._retry_on_exception(attempt.value[1])
        return self._retry_on_result(attempt.value)

    def call(self, /, *args, **kwargs):
        """Call a target with retries, forwarding its arguments unchanged.

        Pass the target first or supply it as ``fn`` if there are no
        positional arguments.
        """
        if args:
            fn, *args = args
        else:
            if "fn" not in kwargs:
                raise TypeError("call() missing required argument: 'fn'")
            fn = kwargs.pop("fn")

        start_ns = time.monotonic_ns()
        attempt_number = 1
        while True:
            if self._before_attempts is not None:
                self._before_attempts(attempt_number)

            try:
                value = fn(*args, **kwargs)
            except Exception:
                attempt = Attempt(sys.exc_info(), attempt_number, True)
            else:
                attempt = Attempt(value, attempt_number, False)

            if not self.should_reject(attempt):
                return attempt.get(self._wrap_exception)

            if self._after_attempts is not None:
                self._after_attempts(attempt_number)

            elapsed_ms = (time.monotonic_ns() - start_ns) / 1_000_000
            if self.stop(attempt_number, elapsed_ms):
                if attempt.has_exception:
                    return attempt.get(self._wrap_exception)
                raise RetryError(attempt)

            sleep_ms = self.wait(attempt_number, elapsed_ms)
            if self._wait_jitter_max > 0:
                sleep_ms += random.random() * self._wait_jitter_max
            if sleep_ms:
                time.sleep(sleep_ms / 1000.0)
            attempt_number += 1
