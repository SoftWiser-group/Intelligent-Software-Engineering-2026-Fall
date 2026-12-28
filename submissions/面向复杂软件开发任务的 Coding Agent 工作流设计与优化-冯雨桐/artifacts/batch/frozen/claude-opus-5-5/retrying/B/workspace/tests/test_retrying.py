import traceback

import pytest

import retrying
from retrying import (MAX_WAIT, Attempt, RetryError, Retrying,
                      _retry_if_exception_of_type, retry)


@pytest.fixture(autouse=True)
def sleeps(monkeypatch):
    recorded = []
    monkeypatch.setattr(retrying.time, "sleep", recorded.append)
    return recorded


class Flaky(object):
    """Raise (or return) a value for the first ``count`` calls, then return True."""

    def __init__(self, count, exc=None, value=None):
        self.count = count
        self.exc = exc
        self.value = value
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.calls <= self.count:
            if self.exc is not None:
                raise self.exc
            return self.value
        return True


# Stop conditions

def test_stop_after_attempt():
    r = Retrying(stop_max_attempt_number=3)
    assert not r.stop(2, 6546)
    assert r.stop(3, 6546)
    assert r.stop(4, 6546)


def test_stop_after_delay():
    r = Retrying(stop_max_delay=1000)
    assert not r.stop(2, 999)
    assert r.stop(2, 1000)
    assert r.stop(2, 1001)


def test_stop_defaults_stored():
    r = Retrying()
    assert r._stop_max_attempt_number == 5
    assert r._stop_max_delay == 100
    assert r._wait_fixed == 1000
    assert r._wait_exponential_max == MAX_WAIT == 2 ** 30 - 1
    assert not r.stop(10 ** 6, 10 ** 9)  # no stop strategy configured


def test_stop_func_and_named_stop():
    r = Retrying(stop_func=lambda n, d: n >= 4, stop_max_attempt_number=1)
    assert not r.stop(3, 0) and r.stop(4, 0)
    r = Retrying(stop="stop_after_attempt", stop_max_attempt_number=2)
    assert r.stop(2, 0)


def test_legacy_explicit_stop_type():
    Retrying(stop="stop_after_attempt")


# Wait strategies

def test_no_sleep():
    assert Retrying().wait(18, 9879) == 0
    assert Retrying(wait="no_sleep", wait_fixed=500).wait(1, 0) == 0


def test_fixed_sleep():
    assert Retrying(wait_fixed=1000).wait(12, 6546) == 1000


def test_incrementing_sleep():
    r = Retrying(wait_incrementing_start=500, wait_incrementing_increment=100)
    assert [r.wait(n, 0) for n in (1, 2, 3)] == [500, 600, 700]
    r = Retrying(wait_incrementing_start=0, wait_incrementing_increment=100,
                 wait_incrementing_max=150)
    assert r.wait(3, 0) == 150


def test_random_sleep():
    r = Retrying(wait_random_min=1000, wait_random_max=2000)
    times = set(r.wait(1, 5000) for _ in range(1000))
    assert len(times) > 1
    assert all(1000 <= t <= 2000 for t in times)


def test_random_sleep_without_min():
    r = Retrying(wait_random_max=2000)
    assert all(0 <= r.wait(1, 0) <= 2000 for _ in range(100))


def test_exponential():
    r = Retrying(wait_exponential_max=100000)
    assert [r.wait(n, 0) for n in range(1, 8)] == [2, 4, 8, 16, 32, 64, 128]


def test_exponential_with_max_and_multiplier():
    r = Retrying(wait_exponential_max=50000, wait_exponential_multiplier=1000)
    assert [r.wait(n, 0) for n in (1, 2, 3, 5, 6, 7)] == \
        [2000, 4000, 8000, 32000, 50000, 50000]


def test_combined_waits_take_max():
    r = Retrying(wait_fixed=300, wait_incrementing_start=100,
                 wait_incrementing_increment=500)
    assert r.wait(2, 0) == 600


def test_wait_func_overrides():
    r = Retrying(wait_func=lambda n, d: n * 10, wait_fixed=999)
    assert r.wait(3, 0) == 30

def test_jitter(sleeps):
    flaky = Flaky(2, exc=IOError("x"))
    Retrying(wait_fixed=1000, wait_jitter_max=200).call(flaky)
    assert len(sleeps) == 2
    assert all(1.0 <= s <= 1.2 for s in sleeps)


# Decorator

def test_bare_decorator_retries_until_success():
    flaky = Flaky(3, exc=ValueError("v"))

    @retry
    def fn():
        return flaky()

    assert fn() is True
    assert flaky.calls == 4


def test_decorator_preserves_name():
    @retry
    def bare():
        pass

    @retry()
    def called():
        pass

    assert bare.__name__ == "bare"
    assert called.__name__ == "called"


def test_stop_max_attempt_number_3_wait_fixed_1000(sleeps):
    flaky = Flaky(10, exc=IOError("down"))

    @retry(stop_max_attempt_number=3, wait_fixed=1000)
    def fn():
        return flaky()

    with pytest.raises(IOError):
        fn()
    assert flaky.calls == 3
    assert sleeps == [1.0, 1.0]


# Exceptions

def test_retry_on_exception_of_type():
    flaky = Flaky(2, exc=IOError("io"))

    @retry(retry_on_exception=_retry_if_exception_of_type(IOError))
    def fn():
        return flaky()

    assert fn() is True and flaky.calls == 3


def test_non_matching_exception_propagates_immediately():
    flaky = Flaky(2, exc=ValueError("bad"))

    @retry(retry_on_exception=(IOError,))
    def fn():
        return flaky()

    with pytest.raises(ValueError):
        fn()
    assert flaky.calls == 1


def test_wrap_exception():
    err = ValueError("wrapped")

    @retry(retry_on_exception=_retry_if_exception_of_type(ValueError),
           wrap_exception=True, stop_max_attempt_number=2)
    def fn():
        raise err

    with pytest.raises(RetryError) as info:
        fn()
    attempt = info.value.last_attempt
    assert attempt.attempt_number == 2
    assert attempt.has_exception and attempt.value[1] is err
    assert str(info.value).startswith("RetryError[Attempts: 2, Error:")


def test_wrap_exception_non_retryable_is_wrapped():
    @retry(retry_on_exception=(IOError,), wrap_exception=True)
    def fn():
        raise ValueError("no retry")

    with pytest.raises(RetryError) as info:
        fn()
    assert isinstance(info.value.last_attempt.value[1], ValueError)


def test_unwrapped_exception_keeps_traceback():
    def deep_failure():
        raise IOError("deep")

    with pytest.raises(IOError) as info:
        Retrying(stop_max_attempt_number=2).call(deep_failure)
    assert "deep_failure" in "".join(traceback.format_tb(info.value.__traceback__))


def test_custom_exception_predicate():
    flaky = Flaky(2, exc=IOError("io"))
    pred = lambda e: isinstance(e, (IOError, ValueError))  # noqa: E731
    assert Retrying(retry_on_exception=pred).call(flaky) is True


# Results

def test_retry_on_result():
    flaky = Flaky(3, value=None)

    @retry(retry_on_result=lambda r: r is None)
    def fn():
        return flaky()

    assert fn() is True and flaky.calls == 4


def test_retry_on_result_gives_up():
    @retry(retry_on_result=lambda r: r is None, stop_max_attempt_number=2)
    def fn():
        return None

    with pytest.raises(RetryError) as info:
        fn()
    assert str(info.value) == "RetryError[Attempts: 2, Value: None]"


def test_preset_result_predicates():
    assert Retrying.always_reject(1) is True
    assert Retrying.never_reject(1) is False
    assert Retrying(retry_on_result=Retrying.never_reject).call(lambda: 5) == 5


# Callbacks

def test_callbacks():
    before, after = [], []
    flaky = Flaky(2, exc=IOError("x"))
    Retrying(stop_max_attempt_number=3, before_attempts=before.append,
             after_attempts=after.append).call(flaky)
    assert before == [1, 2, 3]
    assert after == [1, 2]


# Attempt / RetryError

def test_attempt_get_value():
    assert Attempt("success", 1, False).get() == "success"


def test_attempt_get_raises_original():
    err = ValueError("test")
    with pytest.raises(ValueError) as info:
        Attempt((ValueError, err, None), 1, True).get()
    assert info.value is err


def test_attempt_get_wrapped():
    err = ValueError("test")
    with pytest.raises(RetryError) as info:
        Attempt((ValueError, err, None), 3, True).get(wrap_exception=True)
    assert info.value.last_attempt.attempt_number == 3


def test_retry_error_str():
    e = RetryError(Attempt("v", 3, False))
    assert str(e) == "RetryError[Attempts: 3, Value: v]"


def test_call_passes_arguments():
    r = Retrying()
    assert r.call(lambda a, b=0: a + b, 1, b=2) == 3


def test_version():
    assert retrying.__version__
