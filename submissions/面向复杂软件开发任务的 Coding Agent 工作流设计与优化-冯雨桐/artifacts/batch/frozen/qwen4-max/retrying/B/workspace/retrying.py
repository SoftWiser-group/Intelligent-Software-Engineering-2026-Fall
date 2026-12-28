"""Retrying: a general-purpose retrying library for Python.

Retrying simplifies the task of adding retry behavior to just about
anything. It can be used as a decorator (``@retry`` or ``@retry(...)``)
or through the :class:`Retrying` class directly::

    from retrying import retry, Retrying, RetryError, Attempt

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def unstable():
        ...

    result = Retrying(stop_max_attempt_number=5).call(unstable)
"""

import functools
import random
import sys
import time
import traceback

import six

__author__ = "Retrying contributors"
__version__ = "1.0.0"

# Maximum wait time (in milliseconds) used to cap unbounded strategies.
MAX_WAIT = sys.maxsize


def _retry_if_exception_of_type(retryable_types):
    """Build a predicate that retries when the exception is one of
    ``retryable_types``.

    Args:
        retryable_types: An exception type or tuple of exception types.

    Returns:
        A callable ``f(exception) -> bool`` suitable for
        ``retry_on_exception``.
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
    """An Attempt encapsulates a call to a target function that may end as
    a normal return value from the function or an Exception depending on
    what occurred during the execution.
    """

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        """Return the value of this Attempt or raise its Exception.

        If ``wrap_exception`` is True, the exception is wrapped inside a
        :class:`RetryError` before being raised, preserving the original
        exception information in ``RetryError.last_attempt``.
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
            tb = self.value[2]
            formatted = "".join(traceback.format_tb(tb)) if tb is not None else ""
            return "Attempts: {0}, Error:\n{1}".format(self.attempt_number, formatted)
        else:
            return "Attempts: {0}, Value: {1}".format(self.attempt_number, self.value)


class Retrying(object):
    """Encapsulates a complete retry strategy: stop conditions, wait
    behavior, exception/result filters and lifecycle callbacks.

    Note: a Retrying instance is not thread-safe; create independent
    instances when retrying from multiple threads.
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

        # stop behavior: any configured stop condition triggers a stop.
        stop_funcs = []
        if stop_max_attempt_number is not None:
            stop_funcs.append(self.stop_after_attempt)

        if stop_max_delay is not None:
            stop_funcs.append(self.stop_after_delay)

        if stop_func is not None:
            self.stop = stop_func

        elif stop is None:
            self.stop = lambda attempts, delay: any(f(attempts, delay) for f in stop_funcs)
            # Tag the default chain so equivalent configs compare equal
            # despite per-instance closures.
            self.stop._chain = tuple(f.__name__ for f in stop_funcs)

        else:
            self.stop = getattr(self, stop)

        # wait behavior: the largest configured wait wins.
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
            self.wait._chain = tuple(f.__name__ for f in wait_funcs)

        else:
            self.wait = getattr(self, wait)

        # retry on exception filter
        if retry_on_exception is None:
            self._retry_on_exception = self.always_reject
        else:
            # allows providing a type or tuple of exception types directly
            if isinstance(retry_on_exception, (tuple, type)):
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
        """Stop after the previous attempt >= stop_max_attempt_number."""
        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop after the time from the first attempt >= stop_max_delay
        (milliseconds)."""
        return delay_since_first_attempt_ms >= self._stop_max_delay

    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        """Don't sleep at all before retrying (0 ms)."""
        return 0

    def fixed_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep a fixed amount of time between each retry."""
        return self._wait_fixed

    def random_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep a random amount of time between wait_random_min and
        wait_random_max (milliseconds)."""
        lo, hi = self._wait_random_min, self._wait_random_max
        if lo > hi:
            lo, hi = hi, lo
        return random.randint(lo, hi)

    def incrementing_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep an incremental amount of time after each attempt,
        starting at wait_incrementing_start and increasing by
        wait_incrementing_increment, capped at wait_incrementing_max."""
        result = self._wait_incrementing_start + (self._wait_incrementing_increment * (previous_attempt_number - 1))
        result = min(result, self._wait_incrementing_max)
        if result < 0:
            result = 0
        return result

    def exponential_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep an exponential amount of time between each retry:
        wait_exponential_multiplier * 2 ** attempt_number, capped at
        wait_exponential_max."""
        exp = self._wait_exponential_multiplier * 2 ** previous_attempt_number
        result = min(exp, self._wait_exponential_max)
        if result < 0:
            result = 0
        return result

    @staticmethod
    def never_reject(result):
        """Never retry based on the result."""
        return False

    @staticmethod
    def always_reject(result):
        """Always retry based on the result (or exception)."""
        return True

    def should_reject(self, attempt):
        """Determine whether an Attempt should be rejected (retried).

        Dispatches to the exception filter for failed attempts and to
        the result filter for successful ones.
        """
        if attempt.has_exception:
            return self._retry_on_exception(attempt.value[1])
        else:
            return self._retry_on_result(attempt.value)

    def call(self, fn, *args, **kwargs):
        """Call ``fn(*args, **kwargs)`` with retry logic applied.

        Returns the function result, re-raises its exception, or raises
        :class:`RetryError` when the stop condition is reached while the
        attempt is still being rejected.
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

            delay_since_first_attempt_ms = int(round(time.time() * 1000)) - start_time
            if self.stop(attempt_number, delay_since_first_attempt_ms):
                if not self._wrap_exception and attempt.has_exception:
                    # Re-raise the original exception, preserving traceback.
                    return attempt.get(self._wrap_exception)
                else:
                    raise RetryError(attempt)
            else:
                sleep = self.wait(attempt_number, delay_since_first_attempt_ms)
                if self._wait_jitter_max:
                    jitter = random.random() * self._wait_jitter_max
                    sleep = sleep + max(0, jitter)
                time.sleep(sleep / 1000.0)

            attempt_number += 1

    # -- configuration equivalence ------------------------------------

    _STOP_PARAMS = ("_stop_max_attempt_number", "_stop_max_delay")
    _WAIT_PARAMS = ("_wait_fixed", "_wait_random_min", "_wait_random_max",
                    "_wait_incrementing_start", "_wait_incrementing_increment",
                    "_wait_incrementing_max", "_wait_exponential_multiplier",
                    "_wait_exponential_max", "_wait_jitter_max")

    def _config_key(self):
        key = tuple(getattr(self, name) for name in self._STOP_PARAMS + self._WAIT_PARAMS)

        def strategy_id(fn):
            # Default combined chains compare by their strategy names.
            chain = getattr(fn, "_chain", None)
            if chain is not None:
                return ("chain", chain)
            # Bound strategy methods compare equal across instances;
            # custom stop_func/wait_func compare by identity.
            return getattr(fn, "__func__", fn)

        return key + (strategy_id(self.stop), strategy_id(self.wait))

    def __eq__(self, other):
        if not isinstance(other, Retrying):
            return NotImplemented
        return self._config_key() == other._config_key()

    def __ne__(self, other):
        result = self.__eq__(other)
        if result is NotImplemented:
            return result
        return not result

    def __hash__(self):
        return hash(self._config_key())


def retry_configs_equivalent(a, b):
    """Compare whether two retry configurations are equivalent.

    Accepts two :class:`Retrying` instances (or keyword-argument dicts
    describing their configuration) and compares their stop conditions
    and waiting strategies.

    Returns:
        True if the configurations are equivalent, False otherwise.
    """
    if isinstance(a, dict):
        a = Retrying(**a)
    if isinstance(b, dict):
        b = Retrying(**b)
    return a == b


def retry(*dargs, **dkw):
    """Wrap a function with a new :class:`Retrying` object.

    Supports both ``@retry`` and ``@retry(...)`` decorator syntaxes.
    All positional and keyword arguments are forwarded to the
    :class:`Retrying` constructor.
    """
    # Wrap the function directly for the bare ``@retry`` syntax.
    if len(dargs) == 1 and callable(dargs[0]) and not dkw:
        return retry()(dargs[0])
    else:
        def wrap(f):
            @functools.wraps(f)
            def wrapped_f(*args, **kw):
                return Retrying(*dargs, **dkw).call(f, *args, **kw)

            wrapped_f.retry_config = Retrying(*dargs, **dkw)
            return wrapped_f

        return wrap
