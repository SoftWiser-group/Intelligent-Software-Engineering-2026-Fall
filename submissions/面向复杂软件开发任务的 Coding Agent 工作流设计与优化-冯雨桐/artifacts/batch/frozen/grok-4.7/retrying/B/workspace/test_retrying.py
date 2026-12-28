# -*- coding: utf-8 -*-
"""Focused tests for stop/wait, filters, hooks, jitter, and config equality."""

import random
import time

import pytest

from retrying import (
    MAX_WAIT,
    Attempt,
    RetryError,
    Retrying,
    __version__,
    _retry_if_exception_of_type,
    configs_equal,
    retry,
)


def test_public_import_and_version():
    assert isinstance(__version__, str) and __version__
    assert callable(retry)
    assert issubclass(RetryError, Exception)


def test_decorator_forms_preserve_name_and_return_value():
    @retry
    def bare():
        return "success"

    @retry()
    def empty():
        return "empty"

    calls = {"n": 0}

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def configured():
        calls["n"] += 1
        return "custom"

    assert bare() == "success"
    assert empty() == "empty"
    assert configured() == "custom"
    assert calls["n"] == 1
    assert bare.__name__ == "bare"
    assert empty.__name__ == "empty"
    assert configured.__name__ == "configured"


def test_attempt_and_retry_error_repr():
    ok = Attempt("success", 1, False)
    assert ok.get() == "success"
    assert repr(ok) == "Attempts: 1, Value: success"

    try:
        raise ValueError("test")
    except ValueError:
        import sys
        tb = sys.exc_info()

    bad = Attempt(tb, 2, True)
    with pytest.raises(ValueError, match="test"):
        bad.get()
    with pytest.raises(RetryError) as wrapped:
        bad.get(wrap_exception=True)
    assert wrapped.value.last_attempt is bad
    text = str(wrapped.value)
    assert text.startswith("RetryError[Attempts: 2, Error:\n")
    assert text.endswith("]")
    assert "Error:\n" in repr(bad)


def test_stop_wiring():
    idle = Retrying()
    assert idle.stop(1, 0) is False
    assert idle.stop(99, 10 ** 9) is False
    assert idle._stop_max_attempt_number == 5
    assert idle._stop_max_delay == 100

    by_attempt = Retrying(stop_max_attempt_number=3)
    assert by_attempt.stop(2, 0) is False
    assert by_attempt.stop(3, 0) is True

    by_delay = Retrying(stop_max_delay=5000)
    assert by_delay.stop(1, 4999) is False
    assert by_delay.stop(1, 5000) is True

    both = Retrying(stop_max_attempt_number=3, stop_max_delay=100)
    assert both.stop(1, 100) is True
    assert both.stop(3, 0) is True
    assert both.stop(1, 0) is False

    def custom_stop(attempt_number, delay):
        return attempt_number >= 5 or delay >= 3000

    custom = Retrying(stop_func=custom_stop)
    assert custom.stop is custom_stop
    assert custom.stop(5, 0) is True
    assert custom.stop(1, 3000) is True
    assert custom.stop(1, 0) is False

    named = Retrying(stop="stop_after_attempt", stop_max_attempt_number=2)
    assert named.stop(2, 0) is True
    assert named.stop(1, 0) is False


def test_wait_strategies():
    idle = Retrying()
    assert idle.wait(1, 0) == 0
    assert idle._wait_fixed == 1000
    assert (idle._wait_random_min, idle._wait_random_max) == (0, 1000)
    assert idle._wait_incrementing_start == 0
    assert idle._wait_incrementing_increment == 100
    assert idle._wait_exponential_multiplier == 1
    assert idle._wait_exponential_max == MAX_WAIT == 1073741823
    assert idle._wait_incrementing_max == MAX_WAIT
    assert Retrying.no_sleep(4, 9) == 0

    fixed = Retrying(wait_fixed=1000)
    assert fixed.wait(1, 0) == 1000
    assert fixed.fixed_sleep(8, 0) == 1000

    random.seed(1)
    rand = Retrying(wait_random_min=1, wait_random_max=3)
    assert all(1 <= rand.random_sleep(1, 0) <= 3 for _ in range(20))
    same = Retrying(wait_random_min=500, wait_random_max=500)
    assert same.random_sleep(1, 0) == 500

    inc = Retrying(
        wait_incrementing_start=0,
        wait_incrementing_increment=100,
        wait_incrementing_max=250,
    )
    assert [inc.incrementing_sleep(n, 0) for n in (1, 2, 3, 4)] == [0, 100, 200, 250]
    floored = Retrying(wait_incrementing_start=-40, wait_incrementing_increment=0)
    assert floored.incrementing_sleep(1, 0) == 0

    exp = Retrying(wait_exponential_multiplier=1, wait_exponential_max=10)
    assert [exp.exponential_sleep(n, 0) for n in (1, 2, 3, 4)] == [2, 4, 8, 10]
    negative = Retrying(wait_exponential_multiplier=-5, wait_exponential_max=100)
    assert negative.exponential_sleep(1, 0) == 0

    combined = Retrying(wait_fixed=1000, wait_exponential_multiplier=1, wait_exponential_max=10000)
    assert combined.wait(1, 0) == 1000
    assert combined.wait(10, 0) == 1024

    def wait_func(n, d):
        return 7

    custom = Retrying(wait_func=wait_func, wait_fixed=1000)
    assert custom.wait is wait_func
    assert custom._base_wait is wait_func
    assert custom.wait(1, 0) == 7

    named = Retrying(wait="fixed_sleep", wait_fixed=42)
    assert named.wait(3, 0) == 42

    # Passing only the max still arms exponential (multiplier default 1).
    only_max = Retrying(wait_exponential_max=4)
    assert only_max.exponential_sleep(1, 0) == 2
    assert only_max.exponential_sleep(3, 0) == 4


def test_call_accepts_before_stop_and_raises_retry_error_for_value():
    seq = {"n": 0}

    def flaky():
        seq["n"] += 1
        if seq["n"] < 2:
            return None
        return "ok"

    r = Retrying(stop_max_attempt_number=5, wait_fixed=0, retry_on_result=lambda v: v is None)
    assert r.call(flaky) == "ok"
    assert seq["n"] == 2

    seq["n"] = 0

    def always_none():
        seq["n"] += 1
        return None

    r = Retrying(stop_max_attempt_number=3, wait_fixed=0, retry_on_result=lambda v: v is None)
    with pytest.raises(RetryError) as err:
        r.call(always_none)
    assert err.value.last_attempt.value is None
    assert err.value.last_attempt.attempt_number == 3
    assert seq["n"] == 3


def test_decorator_retries_three_times_then_reraises():
    calls = {"n": 0}

    @retry(stop_max_attempt_number=3, wait_fixed=0)
    def boom():
        calls["n"] += 1
        raise ValueError("nope")

    with pytest.raises(ValueError, match="nope"):
        boom()
    assert calls["n"] == 3


def test_exception_filter_tuple_and_predicate():
    calls = {"n": 0}

    @retry(stop_max_attempt_number=4, wait_fixed=0, retry_on_exception=(IOError,))
    def typed(kind):
        calls["n"] += 1
        if kind == "io":
            raise IOError("disk")
        raise ValueError("bad")

    with pytest.raises(ValueError):
        typed("value")
    assert calls["n"] == 1

    calls["n"] = 0
    with pytest.raises(IOError):
        typed("io")
    assert calls["n"] == 4

    seen = []

    def custom(exc):
        seen.append(exc)
        return isinstance(exc, (IOError, ValueError))

    @retry(stop_max_attempt_number=2, wait_fixed=0, retry_on_exception=custom)
    def both():
        raise ValueError("x")

    with pytest.raises(ValueError):
        both()
    assert len(seen) == 2
    assert all(isinstance(e, ValueError) for e in seen)

    # Default exception policy retries every exception.
    n = {"n": 0}

    @retry(stop_max_attempt_number=2, wait_fixed=0)
    def any_error():
        n["n"] += 1
        raise RuntimeError("r")

    with pytest.raises(RuntimeError):
        any_error()
    assert n["n"] == 2


def test_wrap_exception_only_on_give_up():
    @retry(
        stop_max_attempt_number=2,
        wait_fixed=0,
        retry_on_exception=_retry_if_exception_of_type(ValueError),
        wrap_exception=True,
    )
    def fail():
        raise ValueError("test")

    with pytest.raises(RetryError) as err:
        fail()
    assert isinstance(err.value.last_attempt.value[1], ValueError)
    assert str(err.value.last_attempt.value[1]) == "test"

    @retry(
        stop_max_attempt_number=2,
        wait_fixed=0,
        retry_on_exception=_retry_if_exception_of_type(ValueError),
        wrap_exception=False,
    )
    def fail_raw():
        raise ValueError("raw")

    with pytest.raises(ValueError, match="raw"):
        fail_raw()


def test_result_policy_does_not_see_exceptions():
    seen = {"results": 0}

    def on_result(value):
        seen["results"] += 1
        return value is None

    calls = {"n": 0}

    @retry(stop_max_attempt_number=3, wait_fixed=0, retry_on_result=on_result)
    def raises():
        calls["n"] += 1
        raise IOError("no")

    with pytest.raises(IOError):
        raises()
    # Default exception policy rejects, so the result predicate is not called.
    assert calls["n"] == 3
    assert seen["results"] == 0

    # always_reject retries a value until stop, then RetryError.
    @retry(stop_max_attempt_number=2, wait_fixed=0, retry_on_result=Retrying.always_reject)
    def always():
        return "x"

    with pytest.raises(RetryError) as err:
        always()
    assert err.value.last_attempt.value == "x"

    @retry(stop_max_attempt_number=5, wait_fixed=0, retry_on_result=Retrying.never_reject)
    def never():
        return None

    assert never() is None


def test_callbacks_and_jitter(monkeypatch):
    log = []

    def before(n):
        log.append(("before", n))

    def after(n):
        log.append(("after", n))

    sleeps = []

    def fake_sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(time, "sleep", fake_sleep)
    monkeypatch.setattr("retrying.random.random", lambda: 0.5)

    calls = {"n": 0}

    @retry(
        stop_max_attempt_number=3,
        wait_fixed=1000,
        wait_jitter_max=200,
        before_attempts=before,
        after_attempts=after,
    )
    def unreliable():
        calls["n"] += 1
        raise IOError("x")

    with pytest.raises(IOError):
        unreliable()

    assert calls["n"] == 3
    assert log == [
        ("before", 1), ("after", 1),
        ("before", 2), ("after", 2),
        ("before", 3), ("after", 3),
    ]
    # Two sleeps (not after the final attempt). 1000 + 0.5 * 200 = 1100 ms.
    assert sleeps == [1.1, 1.1]

    # Jitter is not applied when wait_jitter_max is missing / 0.
    sleeps[:] = []

    @retry(stop_max_attempt_number=2, wait_fixed=1000)
    def no_jitter():
        raise IOError("x")

    with pytest.raises(IOError):
        no_jitter()
    assert sleeps == [1.0]


def test_configs_equal():
    a = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    b = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    c = Retrying(stop_max_attempt_number=4, wait_fixed=1000)
    d = Retrying(stop_max_attempt_number=3, wait_fixed=500)
    # Unarmed defaults do not make otherwise-equal configs unequal.
    e = Retrying()
    f = Retrying()
    assert a == b
    assert configs_equal(a, b)
    assert a != c
    assert a != d
    assert e == f
    assert Retrying(wait_fixed=1000) != Retrying(wait_fixed=1000, wait_exponential_multiplier=1)

    def stop_a(n, delay):
        return n >= 2

    def stop_b(n, delay):
        return n >= 2

    def wait_a(n, delay):
        return 1

    assert Retrying(stop_func=stop_a) == Retrying(stop_func=stop_a)
    assert Retrying(stop_func=stop_a) != Retrying(stop_func=stop_b)
    assert Retrying(wait_func=wait_a) == Retrying(wait_func=wait_a)
    assert Retrying(wait_func=wait_a) != Retrying(wait_func=lambda n, d: 1)

    pred = _retry_if_exception_of_type(IOError)

    def before(n):
        return None

    left = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=10,
        wait_jitter_max=5,
        wrap_exception=True,
        retry_on_exception=pred,
        retry_on_result=Retrying.never_reject,
        before_attempts=before,
    )
    right = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=10,
        wait_jitter_max=5,
        wrap_exception=True,
        retry_on_exception=pred,
        retry_on_result=Retrying.never_reject,
        before_attempts=before,
    )
    assert left == right
    other_pred = _retry_if_exception_of_type(IOError)
    assert left != Retrying(
        stop_max_attempt_number=3,
        wait_fixed=10,
        wait_jitter_max=5,
        wrap_exception=True,
        retry_on_exception=other_pred,
        retry_on_result=Retrying.never_reject,
        before_attempts=before,
    )
    assert left != Retrying(
        stop_max_attempt_number=3,
        wait_fixed=10,
        wait_jitter_max=0,
        wrap_exception=True,
        retry_on_exception=pred,
        retry_on_result=Retrying.never_reject,
        before_attempts=before,
    )
    assert left != 1
    assert (left == 1) is False


def test_stop_max_delay_uses_elapsed_time(monkeypatch):
    # Clock jumps so the second attempt observes delay >= stop_max_delay.
    ticks = iter([1000.0, 1000.0, 1006.0])

    def fake_time():
        return next(ticks)

    monkeypatch.setattr(time, "time", fake_time)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    calls = {"n": 0}

    r = Retrying(stop_max_delay=5000, wait_fixed=0)

    def fail():
        calls["n"] += 1
        raise RuntimeError("late")

    with pytest.raises(RuntimeError):
        r.call(fail)
    assert calls["n"] == 2
