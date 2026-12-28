"""Retrying: a general-purpose retry library.

Typical use::

    from retrying import retry, Retrying, RetryError

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def flaky():
        ...

All times are in milliseconds.
"""
import random
import sys
import time
import traceback

import six

__version__ = "1.0.0"

__all__ = ["retry", "Retrying", "RetryError", "Attempt",
           "retry_configs_equal", "MAX_WAIT"]

# Upper bound (ms) used when no explicit maximum wait is given.
MAX_WAIT = 1073741823


def _retry_if_exception_of_type(retryable_types):
    """Return a predicate that is true for instances of ``retryable_types``.

    Args:
        retryable_types: an exception class or a tuple of exception classes.
    Returns:
        A function ``f(exception) -> bool``.
    """
    def _retry_if_exception_these_types(exception):
        return isinstance(exception, retryable_types)

    return _retry_if_exception_these_types


def retry(*dargs, **dkw):
    """Decorator adding retry behaviour to a function.

    Works as ``@retry``, ``@retry()`` and ``@retry(**kwargs)``. Arguments are
    passed through to :class:`Retrying`.
    """
    # Bare usage: @retry
    if len(dargs) == 1 and callable(dargs[0]) and not dkw:
        return retry()(dargs[0])

    def wrap(f):
        @six.wraps(f)
        def wrapped_f(*args, **kw):
            return Retrying(*dargs, **dkw).call(f, *args, **kw)

        return wrapped_f

    return wrap


class Retrying(object):
    """Run a callable repeatedly until it succeeds or a stop condition holds."""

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
        self._wait_exponential_multiplier = 1 if wait_exponential_multiplier is None else wait_exponential_multiplier
        self._wait_exponential_max = MAX_WAIT if wait_exponential_max is None else wait_exponential_max
        self._wait_incrementing_max = MAX_WAIT if wait_incrementing_max is None else wait_incrementing_max
        self._wait_jitter_max = 0 if wait_jitter_max is None else wait_jitter_max
        self._before_attempts = before_attempts
        self._after_attempts = after_attempts

        # Which strategies were explicitly requested (used by equality checks).
        self._stop_name = stop
        self._wait_name = wait
        self._stop_func = stop_func
        self._wait_func = wait_func
        self._active_stops = (stop_max_attempt_number is not None,
                              stop_max_delay is not None)
        self._active_waits = (
            wait_fixed is not None,
            wait_random_min is not None or wait_random_max is not None,
            wait_incrementing_start is not None or wait_incrementing_increment is not None,
            wait_exponential_multiplier is not None or wait_exponential_max is not None,
        )

        # stop behavior: any active condition stops; none active never stops
        stop_funcs = []
        if stop_max_attempt_number is not None:
            stop_funcs.append(self.stop_after_attempt)

        if stop_max_delay is not None:
            stop_funcs.append(self.stop_after_delay)

        if stop_func is not None:
            self.stop = stop_func

        elif stop is None:
            self.stop = lambda attempts, delay: any(f(attempts, delay) for f in stop_funcs)

        else:
            self.stop = getattr(self, stop)

        # wait behavior: the longest active strategy wins; none active -> 0
        wait_funcs = [self.no_sleep]
        if wait_fixed is not None:
            wait_funcs.append(self.fixed_sleep)

        if wait_random_min is not None or wait_random_max is not None:
            wait_funcs.append(self.random_sleep)

        if wait_incrementing_start is not None or wait_incrementing_increment is not None:
            wait_funcs.append(self.incrementing_sleep)

        if wait_exponential_multiplier is not None or wait_exponential_max is not None:
            wait_funcs.append(self.exponential_sleep)

        if wait_func is not None:
            self.wait = wait_func

        elif wait is None:
            self.wait = lambda attempts, delay: max(f(attempts, delay) for f in wait_funcs)

        else:
            self.wait = getattr(self, wait)

        # retry on exception filter
        if retry_on_exception is None:
            self._retry_on_exception = self.always_reject
        else:
            # A class or tuple of classes is accepted in place of a callback.
            if isinstance(retry_on_exception, tuple) or isinstance(retry_on_exception, type):
                retry_on_exception = _retry_if_exception_of_type(retry_on_exception)
            self._retry_on_exception = retry_on_exception

        # retry on result filter
        if retry_on_result is None:
            self._retry_on_result = self.never_reject
        else:
            self._retry_on_result = retry_on_result

        self._wrap_exception = wrap_exception

    # ------------------------------------------------------------------
    # stop conditions
    # ------------------------------------------------------------------
    def stop_after_attempt(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop after the previous attempt >= stop_max_attempt_number."""
        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop after the time from the first attempt >= stop_max_delay."""
        return delay_since_first_attempt_ms >= self._stop_max_delay

    # ------------------------------------------------------------------
    # wait strategies (all return milliseconds)
    # ------------------------------------------------------------------
    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        """Don't sleep at all before retrying."""
        return 0

    def fixed_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep a fixed amount of time between each retry."""
        return max(0, self._wait_fixed)

    def random_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep a random amount between wait_random_min and wait_random_max."""
        return max(0, random.randint(self._wait_random_min, self._wait_random_max))

    def incrementing_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep start + increment * (attempt - 1) ms, capped at the maximum."""
        result = self._wait_incrementing_start + (
            self._wait_incrementing_increment * (previous_attempt_number - 1))
        if result > self._wait_incrementing_max:
            result = self._wait_incrementing_max
        return max(0, result)

    def exponential_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep multiplier * 2**attempt ms, capped at the maximum."""
        result = self._wait_exponential_multiplier * (2 ** previous_attempt_number)
        if result > self._wait_exponential_max:
            result = self._wait_exponential_max
        return max(0, result)

    # ------------------------------------------------------------------
    # result / exception filters
    # ------------------------------------------------------------------
    @staticmethod
    def never_reject(result):
        return False

    @staticmethod
    def always_reject(result):
        return True

    def should_reject(self, attempt):
        """Return True if the attempt must be retried."""
        if attempt.has_exception:
            return bool(self._retry_on_exception(attempt.value[1]))
        return bool(self._retry_on_result(attempt.value))

    # ------------------------------------------------------------------
    # main loop
    # ------------------------------------------------------------------
    def call(self, fn, *args, **kwargs):
        """Call ``fn(*args, **kwargs)``, retrying according to the settings."""
        start_time = int(round(time.time() * 1000))
        attempt_number = 1
        while True:
            if self._before_attempts:
                self._before_attempts(attempt_number)

            try:
                attempt = Attempt(fn(*args, **kwargs), attempt_number, False)
            except Exception:
                attempt = Attempt(sys.exc_info(), attempt_number, True)

            if not self.should_reject(attempt):
                return attempt.get(self._wrap_exception)

            if self._after_attempts:
                self._after_attempts(attempt_number)

            delay_since_first_attempt_ms = int(round(time.time() * 1000)) - start_time
            if self.stop(attempt_number, delay_since_first_attempt_ms):
                if not self._wrap_exception and attempt.has_exception:
                    # Re-raise the original exception with its traceback.
                    attempt.get()
                else:
                    raise RetryError(attempt)
            else:
                sleep = self.wait(attempt_number, delay_since_first_attempt_ms)
                if self._wait_jitter_max:
                    sleep += random.random() * self._wait_jitter_max
                time.sleep(max(0, sleep) / 1000.0)

            attempt_number += 1

    # ------------------------------------------------------------------
    # configuration comparison
    # ------------------------------------------------------------------
    _CONFIG_ATTRS = (
        "_stop_max_attempt_number", "_stop_max_delay", "_wait_fixed",
        "_wait_random_min", "_wait_random_max",
        "_wait_incrementing_start", "_wait_incrementing_increment",
        "_wait_incrementing_max", "_wait_exponential_multiplier",
        "_wait_exponential_max", "_wait_jitter_max",
        "_before_attempts", "_after_attempts",
        "_stop_name", "_wait_name", "_stop_func", "_wait_func",
        "_active_stops", "_active_waits",
        "_retry_on_result", "_wrap_exception",
    )

    def __eq__(self, other):
        if not isinstance(other, Retrying):
            return NotImplemented
        return retry_configs_equal(self, other)

    def __ne__(self, other):
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    def __hash__(self):
        # Consistent with __eq__: hash the same fields it compares.
        return hash(tuple(getattr(self, a) for a in self._CONFIG_ATTRS)
                    + (_exception_filter_key(self),))


def retry_configs_equal(first, second):
    """Return True if two :class:`Retrying` objects are configured equally.

    Compares stop conditions, wait strategies, filters and hooks. Callables
    are compared by identity, except that exception filters built from the
    same tuple/class of types compare equal.
    """
    for attr in Retrying._CONFIG_ATTRS:
        if getattr(first, attr) != getattr(second, attr):
            return False
    return _exception_filter_key(first) == _exception_filter_key(second)


def _exception_filter_key(r):
    f = r._retry_on_exception
    closure = getattr(f, "__closure__", None)
    if getattr(f, "__name__", "") == "_retry_if_exception_these_types" and closure:
        return ("types", closure[0].cell_contents)
    return ("func", f)


class Attempt(object):
    """
    An Attempt encapsulates a call to a target function that may end as a
    normal return value from the function or an Exception depending on what
    occurred during the execution.
    """

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        """
        Return the return value of this Attempt instance or raise an Exception.
        If wrap_exception is true, this Attempt is wrapped inside of a
        RetryError before being raised.
        """
        if self.has_exception:
            if wrap_exception:
                raise RetryError(self)
            else:
                six.reraise(self.value[0], self.value[1], self.value[2])
        else:
            return self.value

    def __repr__(self):
        if self.has_exception:
            return "Attempts: {0}, Error:\n{1}".format(
                self.attempt_number, "".join(traceback.format_tb(self.value[2])))
        else:
            return "Attempts: {0}, Value: {1}".format(self.attempt_number, self.value)


class RetryError(Exception):
    """
    A RetryError encapsulates the last Attempt instance right before giving up.
    """

    def __init__(self, last_attempt):
        self.last_attempt = last_attempt

    def __str__(self):
        return "RetryError[{0}]".format(self.last_attempt)
