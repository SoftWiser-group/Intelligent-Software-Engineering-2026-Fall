"""Retry policies and outcomes. All policy delays are in milliseconds."""

from functools import wraps
import random
import sys
import time
import traceback


__version__ = '1.0.0'
MAX_WAIT = (1 << 30) - 1


class RetryError(Exception):
    """Expose the last rejected attempt to the caller."""

    def __init__(self, last_attempt):
        super().__init__(last_attempt)
        self.last_attempt = last_attempt

    def __str__(self):
        return f"RetryError[{self.last_attempt}]"


class Attempt:
    """A return value or sys.exc_info() triple from a one-based attempt."""

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        if not self.has_exception:
            return self.value
        _, error, tb = self.value
        if wrap_exception:
            raise RetryError(self) from error
        raise error.with_traceback(tb)

    def __repr__(self):
        if self.has_exception:
            frames = ''.join(traceback.format_tb(self.value[2]))
            return f"Attempts: {self.attempt_number}, Error:\n{frames}"
        return f"Attempts: {self.attempt_number}, Value: {self.value}"


def _retry_if_exception_of_type(retryable_types):
    def matches(exception):
        return isinstance(exception, retryable_types)

    return matches


# Only parameters of active strategies participate in policy equality.
_STOP_PARAMETERS = {
    'stop_after_attempt': ('stop_max_attempt_number',),
    'stop_after_delay': ('stop_max_delay',),
}
_WAIT_PARAMETERS = {
    'no_sleep': (),
    'fixed_sleep': ('wait_fixed',),
    'random_sleep': ('wait_random_min', 'wait_random_max'),
    'incrementing_sleep': ('wait_incrementing_start', 'wait_incrementing_increment',
                           'wait_incrementing_max'),
    'exponential_sleep': ('wait_exponential_multiplier', 'wait_exponential_max'),
}


class Retrying:
    """Configure stop tests, wait strategies, outcome predicates and hooks."""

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

        stops = []
        if stop_max_attempt_number is not None:
            stops.append('stop_after_attempt')
        if stop_max_delay is not None:
            stops.append('stop_after_delay')
        waits = []
        if wait_fixed is not None:
            waits.append('fixed_sleep')
        if wait_random_min is not None or wait_random_max is not None:
            waits.append('random_sleep')
        if wait_incrementing_start is not None or wait_incrementing_increment is not None:
            waits.append('incrementing_sleep')
        if wait_exponential_multiplier is not None or wait_exponential_max is not None:
            waits.append('exponential_sleep')

        self.stop, stop_key = self._select(stop_func, stop, stops, _STOP_PARAMETERS, any)
        self.wait, wait_key = self._select(wait_func, wait, waits, _WAIT_PARAMETERS,
                                           lambda delays: max(0, max(delays, default=0)))
        self._retry_on_exception = self.always_reject if retry_on_exception is None else retry_on_exception
        if isinstance(retry_on_exception, tuple) or (
                isinstance(retry_on_exception, type) and issubclass(retry_on_exception, BaseException)):
            types = retry_on_exception if isinstance(retry_on_exception, tuple) else (retry_on_exception,)
            self._retry_on_exception = _retry_if_exception_of_type(types)
            exception_key = frozenset(types)
        else:
            exception_key = id(self._retry_on_exception)
        self._retry_on_result = self.never_reject if retry_on_result is None else retry_on_result
        self._before_attempts = before_attempts
        self._after_attempts = after_attempts
        self._wrap_exception = wrap_exception
        self._configuration = (stop_key, wait_key, self._wait_jitter_max, exception_key,
                               id(self._retry_on_result), wrap_exception,
                               id(before_attempts), id(after_attempts))

    def _select(self, custom, named, enabled, parameters, combine):
        if custom is not None:
            return custom, ('custom', id(custom))
        names = enabled if named is None else [named]
        methods = []
        strategy_keys = []
        for name in names:
            method = getattr(self, name)
            methods.append(method)
            if method is Retrying.no_sleep:
                continue  # An explicit zero wait is equivalent to the default.
            # Bound methods are created on lookup. Compare the underlying function.
            implementation = getattr(method, '__func__', method)
            settings = tuple(getattr(self, '_' + p) for p in parameters.get(name, ()))
            strategy_keys.append((name, id(implementation), settings))
        key = tuple(strategy_keys)
        if named is not None:
            return methods[0], key

        def combined(attempt, delay):
            return combine(method(attempt, delay) for method in methods)

        return combined, key

    def __eq__(self, other):
        if not isinstance(other, Retrying):
            return NotImplemented
        return self._configuration == other._configuration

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
        delay = self._wait_exponential_multiplier * 2 ** previous_attempt_number
        return max(0, min(delay, self._wait_exponential_max))

    def wait_with_jitter(self, attempt_number, elapsed_ms):
        """Return the final delay after applying jitter to the selected wait."""
        delay = self.wait(attempt_number, elapsed_ms)
        if self._wait_jitter_max > 0:
            delay += random.uniform(0, self._wait_jitter_max)
        return delay

    @staticmethod
    def always_reject(result):
        return True

    @staticmethod
    def never_reject(result):
        return False

    def should_reject(self, attempt):
        """Return whether the matching predicate requests another attempt."""
        if attempt.has_exception:
            return bool(self._retry_on_exception(attempt.value[1]))
        return bool(self._retry_on_result(attempt.value))

    def call(self, fn, /, *args, **kwargs):
        """Invoke fn until its outcome is accepted or a stop condition is met."""
        started = time.monotonic_ns()
        number = 1
        while True:
            if self._before_attempts is not None:
                self._before_attempts(number)
            try:
                value = fn(*args, **kwargs)
            except Exception:
                attempt = Attempt(sys.exc_info(), number, True)
            else:
                attempt = Attempt(value, number, False)
            finally:
                if self._after_attempts is not None:
                    self._after_attempts(number)

            if not self.should_reject(attempt):
                return attempt.get(self._wrap_exception)

            elapsed_ms = (time.monotonic_ns() - started) // 1_000_000
            if self.stop(number, elapsed_ms):
                if attempt.has_exception:
                    return attempt.get(self._wrap_exception)
                raise RetryError(attempt)

            time.sleep(self.wait_with_jitter(number, elapsed_ms) / 1000.0)
            number += 1


def retry(*dargs, **dkw):
    """Decorate a function with a retry policy, optionally supplying settings."""
    if len(dargs) == 1 and callable(dargs[0]) and not dkw:
        return retry()(dargs[0])

    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            return Retrying(*dargs, **dkw).call(fn, *args, **kwargs)

        return wrapped

    return decorate
