"""Retrying - a general purpose retrying library for Python.

Retrying exposes a unified API for adding configurable retry behavior to any
callable, either through the ``@retry`` decorator or by calling a ``Retrying``
instance directly.

Typical usage::

    from retrying import retry, Retrying, RetryError, Attempt

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def unstable():
        ...

    result = Retrying(stop_max_attempt_number=5).call(unstable)

All wait/delay values are expressed in **milliseconds**.
"""

import random
import sys
import time
import traceback

import six

__author__ = "Retrying contributors"
__version__ = "1.0.0"

__all__ = [
    "retry",
    "Retrying",
    "RetryError",
    "Attempt",
    "retry_configs_equivalent",
    "_retry_if_exception_of_type",
    "MAX_WAIT",
    "__version__",
]

# Upper bound (in milliseconds) used to cap unbounded waiting strategies.
# sys.maxsize milliseconds is effectively "forever" while still being a
# plain integer that can be compared/combined with user supplied values.
MAX_WAIT = sys.maxsize


def retry(*dargs, **dkw):
    """Wrap a function with a new ``Retrying`` object.

    Supports both the ``@retry`` and ``@retry(...)`` decorator syntaxes.
    Positional and keyword arguments are forwarded verbatim to the
    ``Retrying`` constructor.

    Args:
        *dargs: positional arguments passed to Retrying (or the decorated
            function itself when the bare ``@retry`` syntax is used).
        **dkw: keyword arguments passed to Retrying.

    Returns:
        A decorator (or an already decorated function for bare ``@retry``).
    """
    # bare "@retry" syntax: the single positional argument is the target
    if len(dargs) == 1 and callable(dargs[0]) and not dkw:
        def wrap_simple(f):
            @six.wraps(f)
            def wrapped_f(*args, **kw):
                return Retrying().call(f, *args, **kw)

            return wrapped_f

        return wrap_simple(dargs[0])

    # "@retry(...)" syntax: build a decorator closing over the configuration
    else:
        def wrap(f):
            @six.wraps(f)
            def wrapped_f(*args, **kw):
                return Retrying(*dargs, **dkw).call(f, *args, **kw)

            return wrapped_f

        return wrap


def _retry_if_exception_of_type(retryable_types):
    """Build a predicate that retries on the given exception type(s).

    Args:
        retryable_types: an exception class or a tuple of exception classes.

    Returns:
        A callable accepting an exception instance and returning True when
        the exception is an instance of one of ``retryable_types``.
    """
    def _retry_if_exception_these_types(exception):
        return isinstance(exception, retryable_types)

    return _retry_if_exception_these_types


class RetryError(Exception):
    """A RetryError encapsulates the last Attempt instance right before
    giving up."""

    def __init__(self, last_attempt):
        self.last_attempt = last_attempt
        super(RetryError, self).__init__(last_attempt)

    def __str__(self):
        return "RetryError[{0}]".format(self.last_attempt)


class Attempt(object):
    """An Attempt encapsulates a call to a target function that may end as a
    normal return value from the function or an Exception depending on what
    occurred during the execution.

    Attributes:
        value: the return value of the call, or a ``sys.exc_info()`` style
            ``(type, exception, traceback)`` tuple when the call raised.
        attempt_number: 1-based number of this attempt.
        has_exception: True when the call raised an exception.
    """

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        """Return the value of this Attempt or (re)raise its exception.

        Args:
            wrap_exception: when True an exception Attempt is wrapped inside
                a RetryError before being raised.

        Returns:
            The return value of this Attempt instance.

        Raises:
            The original exception (with its original traceback preserved),
            or RetryError when ``wrap_exception`` is True.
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
                self.attempt_number,
                "".join(traceback.format_tb(self.value[2])))
        else:
            return "Attempts: {0}, Value: {1}".format(
                self.attempt_number, self.value)


class Retrying(object):
    """Core retry engine.

    A Retrying instance holds a complete retry configuration (stop
    conditions, waiting strategy, exception/result filters, callbacks) and
    applies it to any callable via :meth:`call`.

    Note: a Retrying object is not thread-safe; create independent instances
    when retrying from multiple threads.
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
        self._wait_exponential_multiplier = 1 if wait_exponential_multiplier is None else wait_exponential_multiplier
        self._wait_exponential_max = MAX_WAIT if wait_exponential_max is None else wait_exponential_max
        self._wait_incrementing_max = MAX_WAIT if wait_incrementing_max is None else wait_incrementing_max
        self._wait_jitter_max = 0 if wait_jitter_max is None else wait_jitter_max
        self._before_attempts = before_attempts
        self._after_attempts = after_attempts

        # stop behavior: any enabled stop condition may end the retry loop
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

        # wait behavior: the longest enabled wait strategy wins
        wait_funcs = [lambda *args, **kwargs: 0]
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
            # this allows for providing a tuple of exception types that
            # should be allowed to retry on, and avoids having to create
            # a callback that does the same thing
            if isinstance(retry_on_exception, (tuple)):
                retry_on_exception = _retry_if_exception_of_type(
                    retry_on_exception)
            self._retry_on_exception = retry_on_exception

        # retry on result filter
        if retry_on_result is None:
            self._retry_on_result = self.never_reject
        else:
            self._retry_on_result = retry_on_result

        self._wrap_exception = wrap_exception

    def stop_after_attempt(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop after the previous attempt >= stop_max_attempt_number.

        Args:
            previous_attempt_number: The number of the previous attempt
            delay_since_first_attempt_ms: The time since the first attempt (in milliseconds)

        Returns:
            True if the stop condition is met, False otherwise
        """
        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop after the time from the first attempt >= stop_max_delay.

        Args:
            previous_attempt_number: The number of the previous attempt
            delay_since_first_attempt_ms: The time since the first attempt (in milliseconds)

        Returns:
            True if the stop condition is met, False otherwise
        """
        return delay_since_first_attempt_ms >= self._stop_max_delay

    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        """Don't sleep at all before retrying.

        Args:
            previous_attempt_number: The number of the previous attempt
            delay_since_first_attempt_ms: The time since the first attempt (in milliseconds)

        Returns:
            The time to sleep (in milliseconds): always 0.
        """
        return 0

    def fixed_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep a fixed amount of time between each retry.

        Args:
            previous_attempt_number: The number of the previous attempt
            delay_since_first_attempt_ms: The time since the first attempt (in milliseconds)

        Returns:
            The time to sleep (in milliseconds).
        """
        return self._wait_fixed

    def random_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep a random amount of time between wait_random_min and
        wait_random_max.

        Args:
            previous_attempt_number: The number of the previous attempt
            delay_since_first_attempt_ms: The time since the first attempt (in milliseconds)

        Returns:
            The time to sleep (in milliseconds).
        """
        return random.randint(self._wait_random_min, self._wait_random_max)

    def incrementing_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep an incremental amount of time after each attempt, starting
        at wait_incrementing_start and incrementing by
        wait_incrementing_increment, capped at wait_incrementing_max.

        Args:
            previous_attempt_number: The number of the previous attempt
            delay_since_first_attempt_ms: The time since the first attempt (in milliseconds)

        Returns:
            The time to sleep (in milliseconds).
        """
        result = self._wait_incrementing_start + (
            self._wait_incrementing_increment * (previous_attempt_number - 1))
        result = min(result, self._wait_incrementing_max)
        return result

    def exponential_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep an exponential amount of time between each retry:
        ``wait_exponential_multiplier * 2 ** previous_attempt_number``,
        capped at wait_exponential_max.

        Args:
            previous_attempt_number: The number of the previous attempt
            delay_since_first_attempt_ms: The time since the first attempt (in milliseconds)

        Returns:
            The time to sleep (in milliseconds).
        """
        exp = 2 ** previous_attempt_number
        result = self._wait_exponential_multiplier * exp
        if exp < 0 or result > self._wait_exponential_max:
            result = self._wait_exponential_max
        return result

    @staticmethod
    def never_reject(result):
        """Result/exception filter that never rejects (never retries)."""
        return False

    @staticmethod
    def always_reject(result):
        """Result/exception filter that always rejects (always retries)."""
        return True

    def should_reject(self, attempt):
        """Determine whether to reject the attempt (i.e. retry again).

        Args:
            attempt: The Attempt object

        Returns:
            True if the attempt should be rejected, False otherwise
        """
        reject = False
        if attempt.has_exception:
            reject |= self._retry_on_exception(attempt.value[1])
        else:
            reject |= self._retry_on_result(attempt.value)

        return reject

    def call(self, fn, *args, **kwargs):
        """Call ``fn`` applying the configured retry logic.

        Args:
            fn: The function to call
            *args: Positional arguments to pass to the function
            **kwargs: Keyword arguments to pass to the function

        Returns:
            The result of the function call.

        Raises:
            The last exception raised by ``fn`` when retries are exhausted
            (wrapped in a RetryError when wrap_exception is enabled), or a
            RetryError holding the last rejected result Attempt.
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

            if not self.should_reject(attempt):
                return attempt.get(self._wrap_exception)

            if self._after_attempts:
                self._after_attempts(attempt_number)

            delay_since_first_attempt_ms = int(round(time.time() * 1000)) - start_time
            if self.stop(attempt_number, delay_since_first_attempt_ms):
                if not self._wrap_exception and attempt.has_exception:
                    # get() re-raises the original exception with traceback
                    attempt.get()
                else:
                    raise RetryError(attempt)
            else:
                sleep = self.wait(attempt_number, delay_since_first_attempt_ms)
                if self._wait_jitter_max:
                    jitter = random.random() * self._wait_jitter_max
                    sleep = sleep + max(0, jitter)
                time.sleep(sleep / 1000.0)

            attempt_number += 1


def retry_configs_equivalent(left, right, probes=8):
    """Compare whether two Retrying configurations are equivalent.

    Two configurations are considered equivalent when all of their numeric
    configuration parameters match and their effective stop/wait behaviors
    produce identical answers over a range of probe inputs. This works for
    built-in strategies as well as custom ``stop_func``/``wait_func``
    callables.

    Args:
        left: a Retrying instance.
        right: a Retrying instance.
        probes: number of (attempt, delay) samples used to compare the
            effective stop and wait behaviors.

    Returns:
        True if both configurations behave equivalently, False otherwise.
    """
    if not isinstance(left, Retrying) or not isinstance(right, Retrying):
        raise TypeError("retry_configs_equivalent expects Retrying instances")

    if left is right:
        return True

    fields = (
        "_stop_max_attempt_number", "_stop_max_delay",
        "_wait_fixed", "_wait_random_min", "_wait_random_max",
        "_wait_incrementing_start", "_wait_incrementing_increment",
        "_wait_incrementing_max",
        "_wait_exponential_multiplier", "_wait_exponential_max",
        "_wait_jitter_max", "_wrap_exception",
    )
    for field in fields:
        if getattr(left, field) != getattr(right, field):
            return False

    for attempts in range(1, probes + 1):
        delay = attempts * 100
        if bool(left.stop(attempts, delay)) != bool(right.stop(attempts, delay)):
            return False

        # Sample each wait behavior a few times: randomized strategies are
        # compared by their (already matched) bounds, deterministic ones by
        # their exact values.
        lvals = {left.wait(attempts, delay) for _ in range(3)}
        rvals = {right.wait(attempts, delay) for _ in range(3)}
        l_random = len(lvals) > 1
        r_random = len(rvals) > 1
        if l_random != r_random:
            return False
        if not l_random and lvals != rvals:
            return False

    return True
