# -*- coding: utf-8 -*-
"""Retrying: general-purpose retry library.

Public API::

    from retrying import retry, Retrying, RetryError, Attempt
"""

import random
import six
import sys
import time
import traceback

MAX_WAIT = 1073741823

__version__ = "1.3.3"


def _retry_if_exception_of_type(retryable_types):
    """Create a predicate that retries only for the given exception type(s)."""
    def _retry_if_exception_these_types(exception):
        return isinstance(exception, retryable_types)
    return _retry_if_exception_these_types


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
            six.reraise(self.value[0], self.value[1], self.value[2])
        else:
            return self.value

    def __repr__(self):
        if self.has_exception:
            tb = self.value[2]
            formatted = "" if tb is None else "".join(traceback.format_tb(tb))
            return "Attempts: {0}, Error:\n{1}".format(self.attempt_number, formatted)
        else:
            return "Attempts: {0}, Value: {1}".format(self.attempt_number, self.value)


class RetryError(Exception):
    """
    A RetryError encapsulates the last Attempt instance right before giving up.
    """

    def __init__(self, last_attempt):
        self.last_attempt = last_attempt
        super(RetryError, self).__init__(self.__str__())

    def __str__(self):
        return "RetryError[{0}]".format(self.last_attempt)


class Retrying(object):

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
        self._wrap_exception = wrap_exception

        # stop behavior — defaults are stored but not armed unless the kwarg
        # was explicitly provided (not None).
        stop_funcs = []
        if stop_max_attempt_number is not None:
            stop_funcs.append(self.stop_after_attempt)

        if stop_max_delay is not None:
            stop_funcs.append(self.stop_after_delay)

        if stop_func is not None:
            self.stop = stop_func
            self._armed_stop = ("stop_func",)
        elif stop is None:
            self.stop = lambda attempts, delay: any(f(attempts, delay) for f in stop_funcs)
            self._armed_stop = tuple(
                name for name, armed in (
                    ("stop_max_attempt_number", stop_max_attempt_number is not None),
                    ("stop_max_delay", stop_max_delay is not None),
                ) if armed
            )
        else:
            self.stop = getattr(self, stop)
            self._armed_stop = ("stop", stop)

        # wait behavior — unset strategies are not armed; combined waits use max.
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
            base_wait = wait_func
            self._armed_wait = ("wait_func",)
        elif wait is None:
            base_wait = lambda attempts, delay: max(f(attempts, delay) for f in wait_funcs)
            self._armed_wait = tuple(
                name for name, armed in (
                    ("wait_fixed", wait_fixed is not None),
                    ("wait_random", wait_random_min is not None or wait_random_max is not None),
                    ("wait_incrementing",
                     wait_incrementing_start is not None or wait_incrementing_increment is not None),
                    ("wait_exponential",
                     wait_exponential_multiplier is not None or wait_exponential_max is not None),
                ) if armed
            )
        else:
            base_wait = getattr(self, wait)
            self._armed_wait = ("wait", wait)

        # Jitter is part of the wait value so callers of ``wait`` (and ``call``)
        # both observe it. Applied only when wait_jitter_max is truthy.
        self._base_wait = base_wait
        if wait_jitter_max:
            def _wait_with_jitter(attempts, delay, _base=base_wait):
                return _base(attempts, delay) + random.random() * self._wait_jitter_max
            self.wait = _wait_with_jitter
        else:
            self.wait = base_wait

        # retry on exception filter
        if retry_on_exception is None:
            self._retry_on_exception = self.always_reject
        else:
            # this allows for providing a tuple of exception types that
            # should be allowed to retry on, and avoids having to create
            # a callback that does the same thing
            if isinstance(retry_on_exception, tuple):
                retry_on_exception = _retry_if_exception_of_type(
                    retry_on_exception)
            self._retry_on_exception = retry_on_exception

        # retry on result filter
        if retry_on_result is None:
            self._retry_on_result = self.never_reject
        else:
            self._retry_on_result = retry_on_result

    def stop_after_attempt(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop after the previous attempt >= stop_max_attempt_number."""
        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Stop after the time from the first attempt >= stop_max_delay."""
        return delay_since_first_attempt_ms >= self._stop_max_delay

    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        """Don't sleep at all before retrying."""
        return 0

    def fixed_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep a fixed amount of time between each retry."""
        return self._wait_fixed

    def random_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep a random amount of time between wait_random_min and wait_random_max."""
        return random.randint(self._wait_random_min, self._wait_random_max)

    def incrementing_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """
        Sleep an incremental amount of time after each attempt, starting at
        wait_incrementing_start and incrementing by wait_incrementing_increment.
        """
        result = self._wait_incrementing_start + (
            self._wait_incrementing_increment * (previous_attempt_number - 1)
        )
        if result < 0:
            result = 0
        if result > self._wait_incrementing_max:
            result = self._wait_incrementing_max
        return result

    def exponential_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Sleep an exponential amount of time between each retry.

        Wait is ``multiplier * 2 ** previous_attempt_number``, clamped to
        ``[0, wait_exponential_max]``.
        """
        try:
            exp = 2 ** previous_attempt_number
            result = self._wait_exponential_multiplier * exp
        except OverflowError:
            return self._wait_exponential_max
        if result < 0:
            result = 0
        if result > self._wait_exponential_max:
            result = self._wait_exponential_max
        return result

    @staticmethod
    def never_reject(result):
        return False

    @staticmethod
    def always_reject(result):
        return True

    def should_reject(self, attempt):
        """Determine whether to reject the attempt."""
        if attempt.has_exception:
            return self._retry_on_exception(attempt.value[1])
        return self._retry_on_result(attempt.value)

    def call(self, fn, *args, **kwargs):
        """Call the function with retry logic.

        An attempt is accepted before the stop condition is consulted, so a
        successful (non-rejected) call returns immediately. Sleep happens only
        when another attempt will be made. Milliseconds are converted with
        ``time.sleep(ms / 1000.0)``.
        """
        start_time = int(round(time.time() * 1000))
        attempt_number = 1
        while True:
            if self._before_attempts is not None:
                self._before_attempts(attempt_number)

            try:
                attempt = Attempt(fn(*args, **kwargs), attempt_number, False)
            except Exception:
                tb = sys.exc_info()
                attempt = Attempt(tb, attempt_number, True)

            if self._after_attempts is not None:
                self._after_attempts(attempt_number)

            if not self.should_reject(attempt):
                return attempt.get()

            delay_since_first_attempt_ms = int(round(time.time() * 1000)) - start_time
            if self.stop(attempt_number, delay_since_first_attempt_ms):
                if attempt.has_exception and not self._wrap_exception:
                    # Preserve the original traceback.
                    return attempt.get()
                else:
                    raise RetryError(attempt)

            sleep = self.wait(attempt_number, delay_since_first_attempt_ms)
            if sleep < 0:
                sleep = 0
            time.sleep(sleep / 1000.0)

            attempt_number += 1

    def __eq__(self, other):
        if not isinstance(other, Retrying):
            return NotImplemented
        return configs_equal(self, other)

    def __ne__(self, other):
        result = self.__eq__(other)
        if result is NotImplemented:
            return result
        return not result


_STOP_ATTRS = {
    "stop_max_attempt_number": "_stop_max_attempt_number",
    "stop_max_delay": "_stop_max_delay",
}
_WAIT_ATTRS = {
    "wait_fixed": ("_wait_fixed",),
    "wait_random": ("_wait_random_min", "_wait_random_max"),
    "wait_incrementing": (
        "_wait_incrementing_start",
        "_wait_incrementing_increment",
        "_wait_incrementing_max",
    ),
    "wait_exponential": (
        "_wait_exponential_multiplier",
        "_wait_exponential_max",
    ),
}


def configs_equal(left, right):
    """Return True if two Retrying configurations are equivalent.

    Only *armed* stop and wait numbers are compared (defaults that were not
    passed in do not participate). Jitter and the wrap flag must match.
    Exception/result filters and callbacks match by identity. A custom
    ``stop_func`` / ``wait_func`` (or a ``stop`` / ``wait`` method name) is
    equal only when it is the same callable or the same method name.
    """
    if not isinstance(left, Retrying) or not isinstance(right, Retrying):
        return False
    if left._armed_stop != right._armed_stop:
        return False
    if left._armed_wait != right._armed_wait:
        return False

    for key in left._armed_stop:
        if key in _STOP_ATTRS:
            attr = _STOP_ATTRS[key]
            if getattr(left, attr) != getattr(right, attr):
                return False
        elif key == "stop_func":
            if left.stop is not right.stop:
                return False
        elif key == "stop":
            # ("stop", name) is already inside _armed_stop and was compared.
            pass

    for key in left._armed_wait:
        if key in _WAIT_ATTRS:
            for attr in _WAIT_ATTRS[key]:
                if getattr(left, attr) != getattr(right, attr):
                    return False
        elif key == "wait_func":
            if left._base_wait is not right._base_wait:
                return False
        elif key == "wait":
            pass

    if left._wait_jitter_max != right._wait_jitter_max:
        return False
    if bool(left._wrap_exception) != bool(right._wrap_exception):
        return False

    identity_attrs = (
        "_retry_on_exception",
        "_retry_on_result",
        "_before_attempts",
        "_after_attempts",
    )
    for attr in identity_attrs:
        if getattr(left, attr) is not getattr(right, attr):
            return False
    return True


def retry(*dargs, **dkw):
    """Decorator that adds retry behavior to a function.

    Supports both ``@retry`` and ``@retry(...)`` syntax. The wrapped callable
    keeps its ``__name__`` (via ``six.wraps``). A bare ``@retry`` builds a
    default ``Retrying()`` and does not forward the wrapped function as a
    constructor argument.
    """
    # support both @retry and @retry() as valid syntax
    if len(dargs) == 1 and callable(dargs[0]):
        def wrap_simple(f):
            @six.wraps(f)
            def wrapped_f(*args, **kw):
                return Retrying().call(f, *args, **kw)

            return wrapped_f

        return wrap_simple(dargs[0])

    else:
        def wrap(f):
            @six.wraps(f)
            def wrapped_f(*args, **kw):
                return Retrying(*dargs, **dkw).call(f, *args, **kw)

            return wrapped_f

        return wrap
