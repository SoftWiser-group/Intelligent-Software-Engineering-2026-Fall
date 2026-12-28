import os
import subprocess
import sys

import pytest

import retrying
from retrying import (Attempt, RetryError, Retrying, retry,
                      retry_configs_equal, _retry_if_exception_of_type)

HERE = os.path.dirname(os.path.abspath(__file__))


class Flaky(object):
    """Fails `failures` times with `exc`, then returns `value`."""

    def __init__(self, failures, exc=IOError, value="ok"):
        self.failures, self.exc, self.value, self.calls = failures, exc, value, 0

    def __call__(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.exc("fail %d" % self.calls)
        return self.value


# C1 decorator syntax
def test_bare_and_called_decorator_forms():
    @retry
    def a():
        """doc"""
        return 1

    @retry()
    def b():
        return 2

    assert (a(), b()) == (1, 2)
    assert a.__name__ == "a" and a.__doc__ == "doc"


def test_decorator_passes_args():
    @retry(stop_max_attempt_number=2, wait_fixed=1)
    def add(x, y=0):
        return x + y

    assert add(1, y=2) == 3


# C2 stop conditions
def test_stop_max_attempt_number():
    f = Flaky(100)
    with pytest.raises(IOError):
        Retrying(stop_max_attempt_number=3, wait_fixed=1).call(f)
    assert f.calls == 3


def test_stop_max_delay():
    f = Flaky(10 ** 6)
    with pytest.raises(IOError):
        Retrying(stop_max_delay=30, wait_fixed=10).call(f)
    assert 1 < f.calls < 10 ** 6


def test_stop_func_and_named_stop():
    f = Flaky(100)
    with pytest.raises(IOError):
        Retrying(stop_func=lambda n, d: n >= 4).call(f)
    assert f.calls == 4
    f = Flaky(100)
    with pytest.raises(IOError):
        Retrying(stop="stop_after_attempt", stop_max_attempt_number=2).call(f)
    assert f.calls == 2


def test_no_stop_args_retries_until_success():
    f = Flaky(20)
    assert Retrying().call(f) == "ok" and f.calls == 21


# C3 / C4 wait strategies
def test_wait_strategies():
    r = Retrying(wait_fixed=50)
    assert r.wait(1, 0) == 50
    r = Retrying(wait_incrementing_start=10, wait_incrementing_increment=5,
                 wait_incrementing_max=18)
    assert [r.wait(n, 0) for n in (1, 2, 3, 10)] == [10, 15, 18, 18]
    r = Retrying(wait_exponential_multiplier=3, wait_exponential_max=40)
    assert [r.wait(n, 0) for n in (1, 2, 3, 4)] == [6, 12, 24, 40]
    r = Retrying(wait_random_min=5, wait_random_max=9)
    assert all(5 <= r.wait(1, 0) <= 9 for _ in range(50))
    assert Retrying().wait(3, 0) == 0
    assert Retrying(wait_func=lambda n, d: 7).wait(1, 0) == 7
    assert Retrying(wait_fixed=-5).wait(1, 0) == 0


def test_combined_wait_is_max_of_active():
    r = Retrying(wait_fixed=100, wait_incrementing_start=0, wait_incrementing_increment=10)
    assert r.wait(2, 0) == 100


def test_jitter_adds_bounded_sleep(monkeypatch):
    slept = []
    monkeypatch.setattr(retrying.time, "sleep", slept.append)
    Retrying(stop_max_attempt_number=5, wait_fixed=100, wait_jitter_max=50).call(Flaky(3))
    assert len(slept) == 3
    assert all(0.1 <= s <= 0.15 for s in slept)


# C5 exception filters
def test_exception_types_handled_separately():
    f = Flaky(2, exc=IOError)
    assert Retrying(retry_on_exception=_retry_if_exception_of_type(IOError),
                    wait_fixed=1).call(f) == "ok"
    f = Flaky(2, exc=ValueError)
    with pytest.raises(ValueError):
        Retrying(retry_on_exception=_retry_if_exception_of_type(IOError),
                 wait_fixed=1).call(f)
    assert f.calls == 1


def test_exception_tuple_and_callable():
    assert Retrying(retry_on_exception=(IOError, ValueError), wait_fixed=1).call(Flaky(2, ValueError)) == "ok"
    f = Flaky(2, exc=KeyError)
    r = Retrying(retry_on_exception=lambda e: isinstance(e, KeyError), wait_fixed=1)
    assert r.call(f) == "ok"


# C6 result filters
def test_retry_on_result():
    seq = iter([None, None, "v"])
    assert Retrying(retry_on_result=lambda r: r is None, wait_fixed=1).call(lambda: next(seq)) == "v"
    assert Retrying.always_reject(1) is True and Retrying.never_reject(1) is False


# C7 exhaustion
def test_reraises_original_exception_with_traceback():
    with pytest.raises(IOError) as info:
        Retrying(stop_max_attempt_number=2, wait_fixed=1).call(Flaky(5))
    assert info.value.args == ("fail 2",)
    assert info.traceback


def test_wrap_exception_and_rejected_result():
    with pytest.raises(RetryError) as info:
        Retrying(stop_max_attempt_number=2, wait_fixed=1, wrap_exception=True).call(Flaky(5, ValueError))
    last = info.value.last_attempt
    assert last.attempt_number == 2 and isinstance(last.value[1], ValueError)

    with pytest.raises(RetryError) as info:
        Retrying(stop_max_attempt_number=2, wait_fixed=1, retry_on_result=lambda r: True).call(lambda: 5)
    assert info.value.last_attempt.value == 5

    with pytest.raises(RetryError):
        Retrying(retry_on_exception=(IOError,), wrap_exception=True).call(Flaky(1, ValueError))


# C8 hooks
def test_hook_order():
    log = []
    r = Retrying(stop_max_attempt_number=3, wait_fixed=1,
                 before_attempts=lambda n: log.append(("b", n)),
                 after_attempts=lambda n: log.append(("a", n)))
    assert r.call(Flaky(2)) == "ok"
    assert log == [("b", 1), ("a", 1), ("b", 2), ("a", 2), ("b", 3)]


# C9 Attempt and RetryError
def test_attempt_get_and_formats():
    assert Attempt("success", 1, False).get() == "success"
    err = Attempt(("ValueError", ValueError("test"), None), 1, True)
    with pytest.raises(ValueError):
        err.get()
    with pytest.raises(RetryError):
        err.get(wrap_exception=True)
    assert repr(Attempt("x", 2, False)) == "Attempts: 2, Value: x"
    assert str(RetryError(Attempt(("ValueError", ValueError("t"), None), 3, True))).startswith(
        "RetryError[Attempts: 3, Error:")


# C10 call passes args through
def test_call_passes_arguments():
    assert Retrying().call(lambda a, b=0: a - b, 5, b=2) == 3


# C11 equivalence
def test_config_equivalence():
    base = Retrying(stop_max_attempt_number=3, wait_fixed=10, retry_on_exception=(IOError,))
    assert base == Retrying(stop_max_attempt_number=3, wait_fixed=10, retry_on_exception=(IOError,))
    assert retry_configs_equal(base, Retrying(stop_max_attempt_number=3, wait_fixed=10,
                                              retry_on_exception=(IOError,)))
    assert base != Retrying(stop_max_attempt_number=4, wait_fixed=10, retry_on_exception=(IOError,))
    assert base != Retrying(stop_max_attempt_number=3, wait_fixed=20, retry_on_exception=(IOError,))
    assert base != Retrying(stop_max_attempt_number=3, wait_fixed=10, retry_on_exception=(ValueError,))


def test_retrying_is_hashable_and_consistent_with_eq():
    a = Retrying(stop_max_attempt_number=3, wait_fixed=10, retry_on_exception=(IOError,))
    b = Retrying(stop_max_attempt_number=3, wait_fixed=10, retry_on_exception=(IOError,))
    assert hash(a) == hash(b)
    assert len({a, b, Retrying()}) == 2


# C12 packaging
def test_setup_py_metadata():
    out = subprocess.check_output([sys.executable, "setup.py", "--version"], cwd=HERE).decode().split()[-1]
    assert out == retrying.__version__
    with open(os.path.join(HERE, "setup.py")) as f:
        assert "six>=1.7.0" in f.read()
