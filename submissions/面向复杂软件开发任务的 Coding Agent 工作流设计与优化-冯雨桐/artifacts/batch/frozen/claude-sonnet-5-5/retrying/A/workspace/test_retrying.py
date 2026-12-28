import time

import pytest

from retrying import (Attempt, Retrying, RetryError, retry,
                      _retry_if_exception_of_type, __version__)


class Flaky(object):
    def __init__(self, fails, exc=IOError, value="ok"):
        self.fails, self.exc, self.value, self.calls = fails, exc, value, 0

    def __call__(self):
        self.calls += 1
        if self.calls <= self.fails:
            raise self.exc("boom")
        return self.value


def test_version_and_bare_decorators():
    assert __version__
    @retry
    def a():
        return 1
    @retry()
    def b():
        return 2
    assert (a(), b()) == (1, 2)
    assert a.__name__ == "a"


def test_max_attempts_default_retry_on_any_exception():
    f = Flaky(10)
    wrapped = retry(stop_max_attempt_number=3, wait_fixed=1)(f)
    with pytest.raises(IOError):
        wrapped()
    assert f.calls == 3


def test_success_after_retries():
    f = Flaky(2)
    assert Retrying(stop_max_attempt_number=5, wait_fixed=1).call(f) == "ok"
    assert f.calls == 3


def test_stop_max_delay():
    f = Flaky(10 ** 6)
    start = time.time()
    with pytest.raises(IOError):
        Retrying(stop_max_delay=50, wait_fixed=10).call(f)
    assert 0.04 < time.time() - start < 1


def test_stop_func_and_wait_func():
    waits = []
    def w(n, d):
        waits.append(n)
        return 0
    f = Flaky(10)
    with pytest.raises(IOError):
        Retrying(stop_func=lambda n, d: n >= 4, wait_func=w).call(f)
    assert f.calls == 4 and waits == [1, 2, 3]


def test_exception_types_handled_separately():
    f = Flaky(1, exc=ValueError)
    r = Retrying(retry_on_exception=_retry_if_exception_of_type(IOError),
                 wait_fixed=1, stop_max_attempt_number=3)
    with pytest.raises(ValueError):
        r.call(f)
    assert f.calls == 1
    f = Flaky(1, exc=IOError)
    assert r.call(f) == "ok"
    # tuple shortcut
    f = Flaky(1, exc=ValueError)
    assert Retrying(retry_on_exception=(IOError, ValueError), wait_fixed=1,
                    stop_max_attempt_number=3).call(f) == "ok"


def test_wrap_exception_keeps_original():
    f = Flaky(10, exc=ValueError)
    r = Retrying(retry_on_exception=_retry_if_exception_of_type(ValueError),
                 wrap_exception=True, stop_max_attempt_number=2, wait_fixed=1)
    with pytest.raises(RetryError) as ei:
        r.call(f)
    att = ei.value.last_attempt
    assert att.has_exception and att.attempt_number == 2
    assert isinstance(att.value[1], ValueError)
    assert str(ei.value).startswith("RetryError[Attempts: 2")
    # non-retryable exception with wrap_exception is wrapped as well
    with pytest.raises(RetryError):
        Retrying(retry_on_exception=_retry_if_exception_of_type(IOError),
                 wrap_exception=True).call(Flaky(1, exc=ValueError))


def test_retry_on_result():
    vals = iter([None, None, 5])
    r = Retrying(retry_on_result=lambda x: x is None, wait_fixed=1)
    assert r.call(lambda: next(vals)) == 5
    with pytest.raises(RetryError) as ei:
        Retrying(retry_on_result=Retrying.always_reject,
                 stop_max_attempt_number=2, wait_fixed=1).call(lambda: 1)
    assert ei.value.last_attempt.value == 1
    assert Retrying(retry_on_result=Retrying.never_reject).call(lambda: 1) == 1


def test_callbacks():
    ev = []
    f = Flaky(2)
    Retrying(stop_max_attempt_number=5, wait_fixed=1,
             before_attempts=lambda n: ev.append(("b", n)),
             after_attempts=lambda n: ev.append(("a", n))).call(f)
    assert ev == [("b", 1), ("a", 1), ("b", 2), ("a", 2), ("b", 3)]


def test_wait_strategies():
    r = Retrying(wait_fixed=700)
    assert r.fixed_sleep(1, 0) == 700
    r = Retrying(wait_random_min=10, wait_random_max=20)
    assert all(10 <= r.random_sleep(1, 0) <= 20 for _ in range(50))
    r = Retrying(wait_incrementing_start=100, wait_incrementing_increment=50,
                 wait_incrementing_max=180)
    assert [r.incrementing_sleep(n, 0) for n in (1, 2, 3, 4)] == [100, 150, 180, 180]
    r = Retrying(wait_exponential_multiplier=10, wait_exponential_max=100)
    assert [r.exponential_sleep(n, 0) for n in (1, 2, 3, 4, 5)] == [20, 40, 80, 100, 100]
    assert Retrying.no_sleep(3, 0) == 0
    assert Retrying(wait="no_sleep").wait(1, 0) == 0
    assert Retrying(stop="stop_after_attempt", stop_max_attempt_number=2).stop(2, 0)


def test_jitter_adds_delay(monkeypatch):
    slept = []
    monkeypatch.setattr(time, "sleep", slept.append)
    with pytest.raises(IOError):
        Retrying(stop_max_attempt_number=2, wait_fixed=1000,
                 wait_jitter_max=200).call(Flaky(5))
    assert 1.0 <= slept[0] <= 1.2


def test_attempt_object():
    assert Attempt("x", 1, False).get() == "x"
    a = Attempt(("ValueError", ValueError("t"), None), 1, True)
    with pytest.raises(ValueError):
        a.get()
    with pytest.raises(RetryError):
        a.get(wrap_exception=True)
    assert "Attempts: 1" in repr(a)
    assert repr(Attempt(3, 2, False)) == "Attempts: 2, Value: 3"


def test_decorator_args_passed_through():
    @retry(stop_max_attempt_number=2, wait_fixed=1)
    def add(a, b=0):
        return a + b
    assert add(1, b=2) == 3
