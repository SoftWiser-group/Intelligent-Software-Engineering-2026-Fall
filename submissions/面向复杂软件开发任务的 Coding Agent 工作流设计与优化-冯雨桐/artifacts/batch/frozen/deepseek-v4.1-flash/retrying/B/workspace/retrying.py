"""General-purpose retry primitives.

This module provides the :func:`retry` decorator and the :class:`Retrying`
class, together with the small value objects used to describe a failed
attempt.  A retry policy is assembled from a stop condition, a wait strategy,
and predicates deciding which exceptions or return values should be retried.
"""

import random
import sys
import time
import traceback

import six

__version__ = "1.3.4"

__all__ = [
    "retry",
    "Retrying",
    "RetryError",
    "Attempt",
    "_retry_if_exception_of_type",
    "equivalent",
    "__version__",
]

MAX_WAIT = 1073741823


def retry(*dargs, **dkw):
    """Decorator that adds retry behavior to a function.

    Both ``@retry`` and ``@retry(...)`` are supported.  Positional and keyword
    arguments other than a lone callable are forwarded to :class:`Retrying`.

    Args:
        *dargs: Positional arguments for :class:`Retrying`.
        **dkw: Keyword arguments for :class:`Retrying`.

    Returns:
        A decorator, or the decorated callable when used as ``@retry``.
    """
    # Support both @retry and @retry() as valid syntax.
    if len(dargs) == 1 and callable(dargs[0]):
        def wrap_simple(f):
            @six.wraps(f)
            def wrapped_f(*args, **kw):
                return Retrying().call(f, *args, **kw)

            return wrapped_f

        return wrap_simple(dargs[0])

    def wrap(f):
        @six.wraps(f)
        def wrapped_f(*args, **kw):
            return Retrying(*dargs, **dkw).call(f, *args, **kw)

        return wrapped_f

    return wrap


class Attempt(object):
    """The outcome of one call to the target function.

    An attempt either contains a normal return value or a three-item tuple as
    returned by :func:`sys.exc_info`.
    """

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        """Return this attempt's value, or raise its exception.

        Args:
            wrap_exception: If true, raise :class:`RetryError` around this
                attempt instead of raising the original exception.

        Returns:
            The return value of a successful attempt.
        """
        if self.has_exception:
            if wrap_exception:
                raise RetryError(self)
            six.reraise(self.value[0], self.value[1], self.value[2])
        else:
            return self.value

    def __repr__(self):
        if self.has_exception:
            return "Attempts: {0}, Error:\n{1}".format(
                self.attempt_number,
                "".join(traceback.format_tb(self.value[2])),
            )
        else:
            return "Attempts: {0}, Value: {1}".format(
                self.attempt_number, self.value
            )


class RetryError(Exception):
    """Raised when a retry policy gives up.

    The exception carries the last :class:`Attempt`, allowing callers to
    inspect both the attempt number and the underlying error or value.
    """

    def __init__(self, last_attempt):
        self.last_attempt = last_attempt

    def __str__(self):
        return "RetryError[{0}]".format(self.last_attempt)


def _retry_if_exception_of_type(retryable_types):
    """Build a predicate that retries only the given exception types."""
    def _retry_if_exception_these_types(exception):
        return isinstance(exception, retryable_types)

    return _retry_if_exception_these_types


class Retrying(object):
    """Assemble and execute a retry policy."""

    def __init__(self,
                 stop=None, wait=None,
                 stop_max_attempt_number=None,
                 stop_max_delay=None,
                 wait_fixed=None,
                 wait_random_min=None, wait_random_max=None,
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
                 after_attempts=None):

        self._stop_max_attempt_number = (
            5 if stop_max_attempt_number is None
            else stop_max_attempt_number
        )
        self._stop_max_delay = (
            100 if stop_max_delay is None else stop_max_delay
        )
        self._wait_fixed = 1000 if wait_fixed is None else wait_fixed
        self._wait_random_min = (
            0 if wait_random_min is None else wait_random_min
        )
        self._wait_random_max = (
            1000 if wait_random_max is None else wait_random_max
        )
        self._wait_incrementing_start = (
            0 if wait_incrementing_start is None
            else wait_incrementing_start
        )
        self._wait_incrementing_increment = (
            100 if wait_incrementing_increment is None
            else wait_incrementing_increment
        )
        self._wait_exponential_multiplier = (
            1 if wait_exponential_multiplier is None
            else wait_exponential_multiplier
        )
        self._wait_exponential_max = (
            MAX_WAIT if wait_exponential_max is None
            else wait_exponential_max
        )
        self._wait_incrementing_max = (
            MAX_WAIT if wait_incrementing_max is None
            else wait_incrementing_max
        )
        self._wait_jitter_max = (
            0 if wait_jitter_max is None else wait_jitter_max
        )
        self._before_attempts = before_attempts
        self._after_attempts = after_attempts

        # TODO add chaining of stop behaviors
        # stop behavior
        stop_funcs = []
        if stop_max_attempt_number is not None:
            stop_funcs.append(self.stop_after_attempt)

        if stop_max_delay is not None:
            stop_funcs.append(self.stop_after_delay)

        if stop_func is not None:
            self.stop = stop_func
            self._stop_signature = ("custom", stop_func)

        elif stop is None:
            self.stop = lambda attempts, delay: any(
                f(attempts, delay) for f in stop_funcs
            )
            enabled_stops = []
            if stop_max_attempt_number is not None:
                enabled_stops.append(
                    ("attempt", self._stop_max_attempt_number)
                )
            if stop_max_delay is not None:
                enabled_stops.append(("delay", self._stop_max_delay))
            self._stop_signature = frozenset(enabled_stops)

        else:
            self.stop = getattr(self, stop)
            if stop == "stop_after_attempt":
                self._stop_signature = frozenset({
                    ("attempt", self._stop_max_attempt_number)
                })
            elif stop == "stop_after_delay":
                self._stop_signature = frozenset({
                    ("delay", self._stop_max_delay)
                })
            else:
                method = getattr(self, stop)
                self._stop_signature = (
                    "method", stop, getattr(method, "__func__", method)
                )

        # TODO add chaining of wait behaviors
        # wait behavior
        wait_funcs = [lambda *args, **kwargs: 0]
        if wait_fixed is not None:
            wait_funcs.append(self.fixed_sleep)

        if wait_random_min is not None or wait_random_max is not None:
            wait_funcs.append(self.random_sleep)

        if (wait_incrementing_start is not None or
                wait_incrementing_increment is not None):
            wait_funcs.append(self.incrementing_sleep)

        if (wait_exponential_multiplier is not None or
                wait_exponential_max is not None):
            wait_funcs.append(self.exponential_sleep)

        if wait_func is not None:
            self.wait = wait_func
            self._wait_signature = ("custom", wait_func)

        elif wait is None:
            self.wait = lambda attempts, delay: max(
                f(attempts, delay) for f in wait_funcs
            )
            enabled_waits = []
            if wait_fixed is not None:
                enabled_waits.append(("fixed", self._wait_fixed))
            if wait_random_min is not None or wait_random_max is not None:
                enabled_waits.append((
                    "random",
                    self._wait_random_min,
                    self._wait_random_max,
                ))
            if (wait_incrementing_start is not None or
                    wait_incrementing_increment is not None):
                enabled_waits.append((
                    "incrementing",
                    self._wait_incrementing_start,
                    self._wait_incrementing_increment,
                    self._wait_incrementing_max,
                ))
            if (wait_exponential_multiplier is not None or
                    wait_exponential_max is not None):
                enabled_waits.append((
                    "exponential",
                    self._wait_exponential_multiplier,
                    self._wait_exponential_max,
                ))
            self._wait_signature = frozenset(enabled_waits)

        else:
            self.wait = getattr(self, wait)
            if wait == "no_sleep":
                self._wait_signature = frozenset()
            elif wait == "fixed_sleep":
                self._wait_signature = frozenset({
                    ("fixed", self._wait_fixed)
                })
            elif wait == "random_sleep":
                self._wait_signature = frozenset({
                    ("random", self._wait_random_min, self._wait_random_max)
                })
            elif wait == "incrementing_sleep":
                self._wait_signature = frozenset({
                    (
                        "incrementing",
                        self._wait_incrementing_start,
                        self._wait_incrementing_increment,
                        self._wait_incrementing_max,
                    )
                })
            elif wait == "exponential_sleep":
                self._wait_signature = frozenset({
                    (
                        "exponential",
                        self._wait_exponential_multiplier,
                        self._wait_exponential_max,
                    )
                })
            else:
                method = getattr(self, wait)
                self._wait_signature = (
                    "method", wait, getattr(method, "__func__", method)
                )

        # retry on exception filter
        if retry_on_exception is None:
            self._retry_on_exception = self.always_reject
            self._exception_signature = ("always_reject",)
        else:
            # This allows a tuple of exception types to be supplied directly,
            # without creating a callback with the same behavior.
            if isinstance(retry_on_exception, tuple):
                self._exception_signature = (
                    "types", frozenset(retry_on_exception)
                )
                retry_on_exception = _retry_if_exception_of_type(
                    retry_on_exception
                )
            elif retry_on_exception is self.always_reject:
                self._exception_signature = ("always_reject",)
            elif retry_on_exception is self.never_reject:
                self._exception_signature = ("never_reject",)
            else:
                self._exception_signature = (
                    "custom", retry_on_exception
                )
            self._retry_on_exception = retry_on_exception

        # retry on result filter
        if retry_on_result is None:
            self._retry_on_result = self.never_reject
            self._result_signature = ("never_reject",)
        elif retry_on_result is self.never_reject:
            self._retry_on_result = retry_on_result
            self._result_signature = ("never_reject",)
        elif retry_on_result is self.always_reject:
            self._retry_on_result = retry_on_result
            self._result_signature = ("always_reject",)
        else:
            self._retry_on_result = retry_on_result
            self._result_signature = ("custom", retry_on_result)

        self._wrap_exception = wrap_exception
        self._before_attempts_signature = before_attempts
        self._after_attempts_signature = after_attempts

    def equivalent(self, other):
        """Return whether another policy has the same effective settings.

        Equality is structural rather than object-identity based.  Built-in
        stop and wait configurations are normalized, so an explicitly named
        built-in strategy compares equal to the equivalent keyword-configured
        strategy.  Custom callbacks are compared by callable equality.
        """
        if not isinstance(other, Retrying):
            return False
        return (
            self._stop_signature == other._stop_signature
            and self._wait_signature == other._wait_signature
            and self._wait_jitter_max == other._wait_jitter_max
            and self._exception_signature == other._exception_signature
            and self._result_signature == other._result_signature
            and self._wrap_exception == other._wrap_exception
            and self._before_attempts_signature ==
            other._before_attempts_signature
            and self._after_attempts_signature ==
            other._after_attempts_signature
        )

    def __eq__(self, other):
        if not isinstance(other, Retrying):
            return NotImplemented
        return self.equivalent(other)

    def __ne__(self, other):
        result = self.__eq__(other)
        if result is NotImplemented:
            return result
        return not result

    def stop_after_attempt(self, previous_attempt_number,
                           delay_since_first_attempt_ms):
        """Stop once the previous attempt number reaches the configured max."""
        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(self, previous_attempt_number,
                         delay_since_first_attempt_ms):
        """Stop once the elapsed delay reaches the configured maximum."""
        return delay_since_first_attempt_ms >= self._stop_max_delay

    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        """Return a zero millisecond wait."""
        return 0

    def fixed_sleep(self, previous_attempt_number,
                    delay_since_first_attempt_ms):
        """Return the configured fixed wait in milliseconds."""
        return self._wait_fixed

    def random_sleep(self, previous_attempt_number,
                     delay_since_first_attempt_ms):
        """Return a random wait between the configured bounds, inclusive."""
        return random.randint(self._wait_random_min,
                              self._wait_random_max)

    def incrementing_sleep(self, previous_attempt_number,
                           delay_since_first_attempt_ms):
        """Return a linearly increasing wait, capped at the maximum."""
        return min(
            self._wait_incrementing_start +
            self._wait_incrementing_increment *
            (previous_attempt_number - 1),
            self._wait_incrementing_max,
        )

    def exponential_sleep(self, previous_attempt_number,
                          delay_since_first_attempt_ms):
        """Return an exponentially increasing wait, capped at the maximum."""
        exp = 2 ** previous_attempt_number
        result = self._wait_exponential_multiplier * exp
        if result > self._wait_exponential_max:
            result = self._wait_exponential_max
        if result < 0:
            result = 0
        return result

    @staticmethod
    def never_reject(result):
        return False

    @staticmethod
    def always_reject(result):
        return True

    def should_reject(self, attempt):
        """Return whether an attempt should trigger another retry."""
        reject = False
        if attempt.has_exception:
            reject |= self._retry_on_exception(attempt.value[1])
        else:
            reject |= self._retry_on_result(attempt.value)
        return reject

    def call(self, fn, *args, **kwargs):
        """Call ``fn`` with retries until it succeeds or the policy stops.

        Args:
            fn: The callable to invoke.
            *args: Positional arguments for ``fn``.
            **kwargs: Keyword arguments for ``fn``.

        Returns:
            The first accepted return value.

        Raises:
            RetryError: When retrying stops without an accepted result, or
                when ``wrap_exception`` is enabled.
            Exception: The final original exception when retrying stops and
                ``wrap_exception`` is disabled.
        """
        start_time = int(round(time.time() * 1000))
        attempt_number = 1
        while True:
            if self._before_attempts:
                self._before_attempts(attempt_number)

            try:
                attempt = Attempt(fn(*args, **kwargs), attempt_number, False)
            except Exception:
                tb = sys.exc_info()
                attempt = Attempt(tb, attempt_number, True)

            if self._after_attempts:
                self._after_attempts(attempt_number)

            if not self.should_reject(attempt):
                return attempt.get(self._wrap_exception)

            delay_since_first_attempt_ms = (
                int(round(time.time() * 1000)) - start_time
            )
            if self.stop(attempt_number, delay_since_first_attempt_ms):
                if not self._wrap_exception and attempt.has_exception:
                    # Re-raise the final original exception, preserving its
                    # traceback, when wrapping was not requested.
                    raise attempt.get()
                else:
                    raise RetryError(attempt)
            else:
                sleep = self.wait(
                    attempt_number, delay_since_first_attempt_ms
                )
                if self._wait_jitter_max:
                    sleep = sleep + random.randint(0, self._wait_jitter_max)
                time.sleep(sleep / 1000.0)

            attempt_number += 1


def equivalent(first, second):
    """Return whether two :class:`Retrying` configurations are equivalent."""
    if not isinstance(first, Retrying) or not isinstance(second, Retrying):
        return False
    return first.equivalent(second)
