"""A small, general-purpose retrying library.

The module exposes the :func:`retry` decorator, the configurable
:class:`Retrying` helper, and the :class:`Attempt`/:class:`RetryError`
objects used to represent and report failed attempts.

Both of the following forms are supported::

    @retry
    def do_something():
        ...

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def do_something_else():
        ...

The ``Retrying`` class can also be used directly::

    result = Retrying(stop_max_attempt_number=3).call(do_something)
"""

import functools
import logging
import random
import sys
import time
import traceback

from six import reraise

__all__ = ["retry", "Retrying", "RetryError", "Attempt"]

__version__ = "1.3.4"
VERSION = __version__

log = logging.getLogger(__name__)

# The maximum delay (in milliseconds) used by the exponential and
# incrementing wait strategies when no explicit maximum is supplied.
MAX_WAIT = 1073741823


def retry(*dargs, **dkw):
    """Decorate a function so that calls to it are retried.

    ``retry`` supports both a bare decorator and a decorator factory::

        @retry
        def f():
            pass

        @retry(stop_max_attempt_number=3)
        def g():
            pass

    Positional and keyword arguments are forwarded to :class:`Retrying`.
    """

    def wrap(f):
        if len(dargs) == 1 and callable(dargs[0]):
            @functools.wraps(f)
            def wrapped_f(*args, **kw):
                return Retrying().call(f, *args, **kw)
        else:
            @functools.wraps(f)
            def wrapped_f(*args, **kw):
                return Retrying(*dargs, **dkw).call(f, *args, **kw)

        return wrapped_f

    if len(dargs) == 1 and callable(dargs[0]):
        return wrap(dargs[0])
    return wrap


def _retry_if_exception_of_type(retryable_types):
    """Return a filter that accepts exceptions of ``retryable_types``.

    ``retryable_types`` may be a single exception type or a tuple of
    exception types, just like the second argument to ``isinstance``.
    """

    def _retry_if_exception_these_types(exception):
        return isinstance(exception, retryable_types)

    return _retry_if_exception_these_types


class RetryError(Exception):
    """An exception raised when a retry operation gives up.

    The exception carries the final :class:`Attempt` instance so callers can
    inspect the last value or exception and the number of attempts made.
    """

    def __init__(self, last_attempt):
        self.last_attempt = last_attempt

    def __str__(self):
        return "RetryError[{0}]".format(self.last_attempt)


class Attempt(object):
    """The result of one call to the wrapped function.

    If the call succeeded, ``has_exception`` is ``False`` and ``value`` is
    the return value.  If it raised, ``has_exception`` is ``True`` and
    ``value`` is the ``(type, value, traceback)`` tuple returned by
    :func:`sys.exc_info`.
    """

    def __init__(self, value, attempt_number, has_exception):
        self.value = value
        self.attempt_number = attempt_number
        self.has_exception = has_exception

    def get(self, wrap_exception=False):
        """Return this attempt's value or raise its exception.

        When ``wrap_exception`` is true, an exception attempt is turned into
        a :class:`RetryError` rather than re-raising the original exception.
        """

        if self.has_exception:
            if wrap_exception:
                raise RetryError(self)
            # six.reraise preserves the original exception type, message and
            # traceback across Python versions.
            reraise(*self.value)
        else:
            return self.value

    def __repr__(self):
        if self.has_exception:
            return "Attempts: {0}, Error:\n{1}".format(
                self.attempt_number,
                "".join(traceback.format_tb(self.value[2])),
            )
        return "Attempts: {0}, Value: {1}".format(
            self.attempt_number, self.value
        )


class Retrying(object):
    """Configure and execute retry behavior.

    Stop behavior is selected with ``stop_max_attempt_number``,
    ``stop_max_delay``, ``stop_func`` or ``stop``.  Wait behavior is selected
    with one or more of the ``wait_*`` arguments or with ``wait_func``/``wait``.
    Supplying no stop condition means retries continue indefinitely.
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
        self._wait_random_min = (
            0 if wait_random_min is None else wait_random_min
        )
        self._wait_random_max = (
            1000 if wait_random_max is None else wait_random_max
        )
        self._wait_incrementing_start = (
            0 if wait_incrementing_start is None else wait_incrementing_start
        )
        self._wait_incrementing_increment = (
            100
            if wait_incrementing_increment is None
            else wait_incrementing_increment
        )
        self._wait_exponential_multiplier = (
            1
            if wait_exponential_multiplier is None
            else wait_exponential_multiplier
        )
        self._wait_exponential_max = (
            MAX_WAIT if wait_exponential_max is None else wait_exponential_max
        )
        self._wait_incrementing_max = (
            MAX_WAIT
            if wait_incrementing_max is None
            else wait_incrementing_max
        )
        self._wait_jitter_max = (
            0 if wait_jitter_max is None else wait_jitter_max
        )
        self._before_attempts = before_attempts
        self._after_attempts = after_attempts

        # Stop behavior.  Only explicitly configured stop strategies are
        # active.  With no stop strategy at all, Retrying keeps trying.
        stop_funcs = []
        if stop_max_attempt_number is not None:
            stop_funcs.append(self.stop_after_attempt)

        if stop_max_delay is not None:
            stop_funcs.append(self.stop_after_delay)

        if stop_func is not None:
            self.stop = stop_func
        elif stop is None:
            self.stop = lambda attempts, delay: any(
                f(attempts, delay) for f in stop_funcs
            )
        elif callable(stop):
            self.stop = stop
        else:
            self.stop = getattr(self, stop)

        # Wait behavior.  The initial zero-valued function lets users combine
        # wait strategies; the largest requested delay wins.
        wait_funcs = [lambda *args, **kwargs: 0]
        if wait_fixed is not None:
            wait_funcs.append(self.fixed_sleep)

        if wait_random_min is not None or wait_random_max is not None:
            wait_funcs.append(self.random_sleep)

        if (
            wait_incrementing_start is not None
            or wait_incrementing_increment is not None
        ):
            wait_funcs.append(self.incrementing_sleep)

        if (
            wait_exponential_multiplier is not None
            or wait_exponential_max is not None
        ):
            wait_funcs.append(self.exponential_sleep)

        if wait_func is not None:
            self.wait = wait_func
        elif wait is None:
            self.wait = lambda attempts, delay: max(
                f(attempts, delay) for f in wait_funcs
            )
        elif callable(wait):
            self.wait = wait
        else:
            self.wait = getattr(self, wait)

        # Exception filter.  In addition to callbacks, it is convenient to
        # pass an exception type or tuple of exception types directly.
        if retry_on_exception is None:
            self._retry_on_exception = self.always_reject
        else:
            if isinstance(retry_on_exception, tuple):
                retry_on_exception = _retry_if_exception_of_type(
                    retry_on_exception
                )
            elif isinstance(retry_on_exception, list):
                retry_on_exception = _retry_if_exception_of_type(
                    tuple(retry_on_exception)
                )
            elif isinstance(retry_on_exception, type) and issubclass(
                retry_on_exception, BaseException
            ):
                retry_on_exception = _retry_if_exception_of_type(
                    retry_on_exception
                )
            self._retry_on_exception = retry_on_exception

        # Result filter.
        if retry_on_result is None:
            self._retry_on_result = self.never_reject
        else:
            self._retry_on_result = retry_on_result

        self._wrap_exception = wrap_exception

    def stop_after_attempt(
        self, previous_attempt_number, delay_since_first_attempt_ms
    ):
        """Stop after ``stop_max_attempt_number`` attempts have completed."""

        return previous_attempt_number >= self._stop_max_attempt_number

    def stop_after_delay(
        self, previous_attempt_number, delay_since_first_attempt_ms
    ):
        """Stop once ``stop_max_delay`` milliseconds have elapsed."""

        return delay_since_first_attempt_ms >= self._stop_max_delay

    @staticmethod
    def no_sleep(previous_attempt_number, delay_since_first_attempt_ms):
        """Return a zero wait time."""

        return 0

    def fixed_sleep(self, previous_attempt_number, delay_since_first_attempt_ms):
        """Return the configured fixed wait time in milliseconds."""

        return self._wait_fixed

    def random_sleep(
        self, previous_attempt_number, delay_since_first_attempt_ms
    ):
        """Return a random wait time in milliseconds."""

        return random.randint(self._wait_random_min, self._wait_random_max)

    def incrementing_sleep(
        self, previous_attempt_number, delay_since_first_attempt_ms
    ):
        """Return the wait for an incrementing delay strategy.

        The first retry waits ``wait_incrementing_start`` milliseconds and
        every subsequent retry adds ``wait_incrementing_increment``.  The
        result is capped at ``wait_incrementing_max``.
        """

        sleep = self._wait_incrementing_start + (
            self._wait_incrementing_increment * (previous_attempt_number - 1)
        )
        sleep = min(sleep, self._wait_incrementing_max)
        return sleep

    def exponential_sleep(
        self, previous_attempt_number, delay_since_first_attempt_ms
    ):
        """Return the wait for an exponential backoff strategy.

        The delay is ``2 ** previous_attempt_number`` multiplied by
        ``wait_exponential_multiplier``, capped at
        ``wait_exponential_max``.
        """

        exp = 2**previous_attempt_number * self._wait_exponential_multiplier
        if exp > self._wait_exponential_max:
            exp = self._wait_exponential_max
        return exp

    @staticmethod
    def never_reject(result):
        return False

    @staticmethod
    def always_reject(result):
        return True

    def should_reject(self, attempt):
        """Return whether the attempt should trigger another try."""

        if attempt.has_exception:
            return bool(self._retry_on_exception(attempt.value[1]))
        return bool(self._retry_on_result(attempt.value))

    def call(self, fn, *args, **kwargs):
        """Call ``fn`` and retry according to this instance's configuration.

        The return value of the first non-rejected attempt is returned.  If
        the retry operation gives up on an exception, ``RetryError`` is
        raised (unless ``wrap_exception`` is true, in which case the final
        exception is wrapped in ``RetryError`` as well).  A rejected return
        value from which there is no reason to retry is returned unchanged.
        """

        start_time = int(round(time.time() * 1000))
        attempt_number = 1

        while True:
            if self._before_attempts:
                self._before_attempts(attempt_number)

            try:
                attempt = Attempt(fn(*args, **kwargs), attempt_number, False)
            except BaseException:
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
                    # The original exception is intentionally wrapped once the
                    # stop condition is reached.
                    raise RetryError(attempt)
                return attempt.get(self._wrap_exception)

            sleep = self.wait(attempt_number, delay_since_first_attempt_ms)
            if self._wait_jitter_max:
                sleep = sleep + random.uniform(0, self._wait_jitter_max)
            time.sleep(sleep / 1000.0)

            attempt_number += 1
