"""Test suite for the retrying library.

Run with: python -m pytest -q
"""

import sys
import time

import pytest

from retrying import (
    retry,
    Retrying,
    RetryError,
    Attempt,
    MAX_WAIT,
    __version__,
    _retry_if_exception_of_type,
    retry_configs_equivalent,
)


# ---------------------------------------------------------------------------
# Node 1: decorator syntax parsing
# ---------------------------------------------------------------------------

def test_bare_retry_decorator_success():
    @retry
    def ok():
        return 42

    assert ok() == 42


def test_configured_retry_decorator_success():
    @retry(stop_max_attempt_number=3, wait_fixed=1)
    def ok():
        return "success"

    assert ok() == "success"


def test_decorator_preserves_metadata_and_arguments():
    @retry(stop_max_attempt_number=3, wait_fixed=1)
    def add(a, b=0):
        """docstring"""
        return a + b

    assert add.__name__ == "add"
    assert add.__doc__ == "docstring"
    assert add(1, b=2) == 3


def test_retry_decorator_retries_three_times():
    calls = []

    @retry(stop_max_attempt_number=3, wait_fixed=1)
    def always_fails():
        calls.append(1)
        raise IOError("nope")

    with pytest.raises(IOError):
        always_fails()
    assert len(calls) == 3


def test_bare_decorator_retries_until_success():
    # With no explicit stop parameter, no stop condition is enabled and the
    # bare decorator keeps retrying (with no wait) until the call succeeds.
    calls = []

    @retry
    def flaky():
        calls.append(1)
        if len(calls) < 7:
            raise ValueError("nope")
        return "finally"

    assert flaky() == "finally"
    assert len(calls) == 7


def test_decorator_recovers_before_stop():
    state = {"n": 0}

    @retry(stop_max_attempt_number=5, wait_fixed=1)
    def flaky():
        state["n"] += 1
        if state["n"] < 3:
            raise IOError("later")
        return "recovered"

    assert flaky() == "recovered"
    assert state["n"] == 3


def test_retry_returns_decorator_when_called_with_kwargs():
    decorator = retry(stop_max_attempt_number=2, wait_fixed=1)
    assert callable(decorator)

    @decorator
    def ok():
        return 7

    assert ok() == 7


# ---------------------------------------------------------------------------
# Node 2: stop condition management
# ---------------------------------------------------------------------------

def test_stop_after_attempt():
    r = Retrying(stop_max_attempt_number=3)
    assert not r.stop_after_attempt(1, 0)
    assert not r.stop_after_attempt(2, 0)
    assert r.stop_after_attempt(3, 0)
    assert r.stop_after_attempt(4, 10000)


def test_stop_after_delay():
    r = Retrying(stop_max_delay=500)
    assert not r.stop_after_delay(1, 499)
    assert r.stop_after_delay(1, 500)
    assert r.stop_after_delay(10, 501)


def test_stop_max_delay_bounds_retries():
    r = Retrying(stop_max_delay=50, wait_fixed=20)
    calls = []

    def fail():
        calls.append(1)
        raise IOError("x")

    start = time.time()
    with pytest.raises(IOError):
        r.call(fail)
    elapsed_ms = (time.time() - start) * 1000
    assert elapsed_ms >= 50
    assert len(calls) >= 2


def test_custom_stop_func():
    def custom_stop(attempt_number, delay):
        return attempt_number >= 4

    r = Retrying(stop_func=custom_stop, wait_fixed=1)
    calls = []

    def fail():
        calls.append(1)
        raise IOError("x")

    with pytest.raises(IOError):
        r.call(fail)
    assert len(calls) == 4


def test_stop_by_name():
    r = Retrying(stop="stop_after_attempt", stop_max_attempt_number=2,
                 wait_fixed=1)
    calls = []

    def fail():
        calls.append(1)
        raise IOError("x")

    with pytest.raises(IOError):
        r.call(fail)
    assert len(calls) == 2


def test_combined_stop_conditions_any_wins():
    r = Retrying(stop_max_attempt_number=100, stop_max_delay=30, wait_fixed=10)
    calls = []

    def fail():
        calls.append(1)
        raise IOError("x")

    with pytest.raises(IOError):
        r.call(fail)
    assert len(calls) < 100


# ---------------------------------------------------------------------------
# Node 3: waiting strategies
# ---------------------------------------------------------------------------

def test_no_sleep():
    assert Retrying.no_sleep(1, 0) == 0
    assert Retrying.no_sleep(10, 100000) == 0


def test_fixed_sleep():
    r = Retrying(wait_fixed=1000)
    assert r.fixed_sleep(1, 0) == 1000
    assert r.fixed_sleep(5, 12345) == 1000
    assert r.wait(3, 0) == 1000


def test_random_sleep_bounds():
    r = Retrying(wait_random_min=500, wait_random_max=2000)
    for attempt in range(1, 20):
        assert 500 <= r.random_sleep(attempt, 0) <= 2000
        assert 500 <= r.wait(attempt, 0) <= 2000


def test_incrementing_sleep():
    r = Retrying(wait_incrementing_start=100, wait_incrementing_increment=50)
    assert r.incrementing_sleep(1, 0) == 100
    assert r.incrementing_sleep(2, 0) == 150
    assert r.incrementing_sleep(3, 0) == 200


def test_incrementing_sleep_capped():
    r = Retrying(wait_incrementing_start=0, wait_incrementing_increment=100,
                 wait_incrementing_max=250)
    assert r.incrementing_sleep(1, 0) == 0
    assert r.incrementing_sleep(3, 0) == 200
    assert r.incrementing_sleep(4, 0) == 250
    assert r.incrementing_sleep(100, 0) == 250


def test_exponential_sleep():
    r = Retrying(wait_exponential_multiplier=1)
    assert r.exponential_sleep(1, 0) == 2
    assert r.exponential_sleep(2, 0) == 4
    assert r.exponential_sleep(3, 0) == 8
    assert r.exponential_sleep(10, 0) == 1024


def test_exponential_sleep_multiplier_and_cap():
    r = Retrying(wait_exponential_multiplier=100, wait_exponential_max=1000)
    assert r.exponential_sleep(1, 0) == 200
    assert r.exponential_sleep(2, 0) == 400
    assert r.exponential_sleep(3, 0) == 800
    assert r.exponential_sleep(4, 0) == 1000
    assert r.exponential_sleep(40, 0) == 1000


def test_custom_wait_func():
    r = Retrying(wait_func=lambda attempts, delay: attempts * 7)
    assert r.wait(1, 0) == 7
    assert r.wait(3, 500) == 21


def test_wait_by_name():
    r = Retrying(wait="fixed_sleep", wait_fixed=33)
    assert r.wait(1, 0) == 33


def test_wait_strategies_combine_by_max():
    r = Retrying(wait_fixed=100, wait_exponential_multiplier=100)
    # attempt 1: max(100, 200) == 200; attempt 5: max(100, 3200) == 3200
    assert r.wait(1, 0) == 200
    assert r.wait(5, 0) == 3200


def test_call_sleeps_between_attempts(monkeypatch):
    slept = []
    import retrying as retrying_module
    monkeypatch.setattr(retrying_module.time, "sleep",
                        lambda s: slept.append(s))

    r = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    with pytest.raises(IOError):
        r.call(lambda: (_ for _ in ()).throw(IOError("x")))
    assert slept == [1.0, 1.0]  # no sleep after the final attempt


# ---------------------------------------------------------------------------
# Node 4: exception handling mechanism
# ---------------------------------------------------------------------------

def test_retry_if_exception_of_type_helper():
    predicate = _retry_if_exception_of_type(IOError)
    assert predicate(IOError("x"))
    assert not predicate(ValueError("x"))

    predicate = _retry_if_exception_of_type((IOError, ValueError))
    assert predicate(IOError("x"))
    assert predicate(ValueError("x"))
    assert not predicate(KeyError("x"))


def test_ioerror_and_valueerror_handled_separately():
    io_calls, value_calls = [], []

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           retry_on_exception=_retry_if_exception_of_type(IOError))
    def io_op():
        io_calls.append(1)
        raise IOError("io")

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           retry_on_exception=_retry_if_exception_of_type(IOError))
    def value_op():
        value_calls.append(1)
        raise ValueError("value")

    with pytest.raises(IOError):
        io_op()
    with pytest.raises(ValueError):
        value_op()

    assert len(io_calls) == 3      # retried: matching type
    assert len(value_calls) == 1   # not retried: non-matching type


def test_retry_on_exception_tuple():
    calls = []

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           retry_on_exception=(IOError, ValueError))
    def op():
        calls.append(1)
        raise ValueError("v")

    with pytest.raises(ValueError):
        op()
    assert len(calls) == 3


def test_wrap_exception_preserves_original_info():
    original = ValueError("original message")

    @retry(stop_max_attempt_number=2, wait_fixed=1,
           retry_on_exception=_retry_if_exception_of_type(ValueError),
           wrap_exception=True)
    def op():
        raise original

    with pytest.raises(RetryError) as excinfo:
        op()

    err = excinfo.value
    assert err.last_attempt.attempt_number == 2
    assert err.last_attempt.has_exception
    assert err.last_attempt.value[1] is original
    assert str(err).startswith("RetryError[Attempts: 2, Error:")


def test_original_traceback_is_preserved():
    r = Retrying(stop_max_attempt_number=2, wait_fixed=1)

    def boom():
        raise KeyError("deep")

    try:
        r.call(boom)
    except KeyError:
        tb = sys.exc_info()[2]
        frames = []
        while tb is not None:
            frames.append(tb.tb_frame.f_code.co_name)
            tb = tb.tb_next
        assert "boom" in frames
    else:
        pytest.fail("expected KeyError")


def test_custom_exception_judgment_function():
    calls = []

    def retry_on_io_or_value(exception):
        return isinstance(exception, (IOError, ValueError))

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           retry_on_exception=retry_on_io_or_value)
    def op():
        calls.append(1)
        raise IOError("x")

    with pytest.raises(IOError):
        op()
    assert len(calls) == 3


# ---------------------------------------------------------------------------
# Node 5: result validation system
# ---------------------------------------------------------------------------

def test_retry_on_result_none():
    results = iter([None, None, "payload"])

    @retry(retry_on_result=lambda result: result is None,
           stop_max_attempt_number=5, wait_fixed=1)
    def api_call():
        return next(results)

    assert api_call() == "payload"


def test_retry_on_result_exhausted_raises_retryerror():
    @retry(retry_on_result=lambda result: result is None,
           stop_max_attempt_number=3, wait_fixed=1)
    def api_call():
        return None

    with pytest.raises(RetryError) as excinfo:
        api_call()
    assert excinfo.value.last_attempt.attempt_number == 3
    assert excinfo.value.last_attempt.value is None
    assert not excinfo.value.last_attempt.has_exception


def test_never_reject_and_always_reject_presets():
    assert Retrying.never_reject(None) is False
    assert Retrying.always_reject("anything") is True

    calls = []

    @retry(retry_on_result=Retrying.always_reject,
           stop_max_attempt_number=3, wait_fixed=1)
    def always_retry():
        calls.append(1)
        return "fine"

    with pytest.raises(RetryError):
        always_retry()
    assert len(calls) == 3

    calls2 = []

    @retry(retry_on_result=Retrying.never_reject)
    def never_retry():
        calls2.append(1)
        return None

    assert never_retry() is None
    assert len(calls2) == 1


def test_should_reject_dispatch():
    r = Retrying(retry_on_exception=_retry_if_exception_of_type(IOError),
                 retry_on_result=lambda v: v is None)
    assert r.should_reject(Attempt((IOError, IOError("x"), None), 1, True))
    assert not r.should_reject(Attempt((ValueError, ValueError("x"), None), 1, True))
    assert r.should_reject(Attempt(None, 1, False))
    assert not r.should_reject(Attempt("ok", 1, False))


# ---------------------------------------------------------------------------
# Node 6: callback function system
# ---------------------------------------------------------------------------

def test_before_and_after_callbacks_order():
    events = []

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           before_attempts=lambda n: events.append(("before", n)),
           after_attempts=lambda n: events.append(("after", n)))
    def fail():
        events.append(("call", len([e for e in events if e[0] == "call"]) + 1))
        raise IOError("x")

    with pytest.raises(IOError):
        fail()

    assert events == [
        ("before", 1), ("call", 1), ("after", 1),
        ("before", 2), ("call", 2), ("after", 2),
        ("before", 3), ("call", 3), ("after", 3),
    ]


def test_callbacks_on_success_only_before_runs():
    events = []

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           before_attempts=lambda n: events.append(("before", n)),
           after_attempts=lambda n: events.append(("after", n)))
    def ok():
        return 1

    assert ok() == 1
    assert events == [("before", 1)]


# ---------------------------------------------------------------------------
# Node 7: Attempt result encapsulation
# ---------------------------------------------------------------------------

def test_attempt_success_get():
    attempt = Attempt("success", 1, False)
    assert attempt.get() == "success"
    assert attempt.get(wrap_exception=True) == "success"
    assert repr(attempt) == "Attempts: 1, Value: success"


def test_attempt_exception_get_reraises():
    exc = ValueError("test")
    attempt = Attempt((ValueError, exc, None), 1, True)
    with pytest.raises(ValueError) as excinfo:
        attempt.get()
    assert excinfo.value is exc


def test_attempt_exception_get_wrapped():
    exc = ValueError("test")
    attempt = Attempt(("ValueError", exc, None), 1, True)
    with pytest.raises(RetryError) as excinfo:
        attempt.get(wrap_exception=True)
    assert excinfo.value.last_attempt is attempt


def test_attempt_repr_with_traceback():
    try:
        raise IOError("bad")
    except IOError:
        attempt = Attempt(sys.exc_info(), 2, True)
    text = repr(attempt)
    assert text.startswith("Attempts: 2, Error:")
    assert "test_attempt_repr_with_traceback" in text


# ---------------------------------------------------------------------------
# Node 8: retry error handling
# ---------------------------------------------------------------------------

def test_retry_error_str_and_last_attempt():
    last_attempt = Attempt((ValueError, ValueError("test"), None), 3, True)
    err = RetryError(last_attempt)
    assert err.last_attempt is last_attempt
    assert str(err) == "RetryError[{0}]".format(last_attempt)
    assert str(err).startswith("RetryError[Attempts: 3, Error:")


def test_retry_error_from_result_rejection_context():
    r = Retrying(stop_max_attempt_number=2, wait_fixed=1,
                 retry_on_result=lambda v: v < 10)
    with pytest.raises(RetryError) as excinfo:
        r.call(lambda: 5)
    err = excinfo.value
    assert err.last_attempt.attempt_number == 2
    assert err.last_attempt.get() == 5


# ---------------------------------------------------------------------------
# Node 9: jitter mechanism
# ---------------------------------------------------------------------------

def test_jitter_added_to_fixed_wait(monkeypatch):
    slept = []
    import retrying as retrying_module
    monkeypatch.setattr(retrying_module.time, "sleep", lambda s: slept.append(s))
    monkeypatch.setattr(retrying_module.random, "random", lambda: 0.5)

    r = Retrying(stop_max_attempt_number=3, wait_fixed=1000, wait_jitter_max=200)
    with pytest.raises(IOError):
        r.call(lambda: (_ for _ in ()).throw(IOError("x")))
    # 1000ms + 0.5 * 200ms == 1100ms == 1.1s
    assert slept == [1.1, 1.1]


def test_jitter_bounds(monkeypatch):
    slept = []
    import retrying as retrying_module
    monkeypatch.setattr(retrying_module.time, "sleep", lambda s: slept.append(s))

    r = Retrying(stop_max_attempt_number=4, wait_fixed=100, wait_jitter_max=50)
    with pytest.raises(IOError):
        r.call(lambda: (_ for _ in ()).throw(IOError("x")))
    assert len(slept) == 3
    for s in slept:
        assert 0.1 <= s <= 0.15


def test_no_jitter_by_default(monkeypatch):
    slept = []
    import retrying as retrying_module
    monkeypatch.setattr(retrying_module.time, "sleep", lambda s: slept.append(s))

    r = Retrying(stop_max_attempt_number=2, wait_fixed=100)
    with pytest.raises(IOError):
        r.call(lambda: (_ for _ in ()).throw(IOError("x")))
    assert slept == [0.1]


# ---------------------------------------------------------------------------
# Node 10: configuration parameter management + equivalence
# ---------------------------------------------------------------------------

def test_default_configuration_values():
    r = Retrying()
    assert r._stop_max_attempt_number == 5
    assert r._stop_max_delay == 100
    assert r._wait_fixed == 1000
    assert r._wait_random_min == 0
    assert r._wait_random_max == 1000
    assert r._wait_incrementing_start == 0
    assert r._wait_incrementing_increment == 100
    assert r._wait_incrementing_max == MAX_WAIT
    assert r._wait_exponential_multiplier == 1
    assert r._wait_exponential_max == MAX_WAIT
    assert r._wait_jitter_max == 0
    assert r._wrap_exception is False
    assert r._before_attempts is None
    assert r._after_attempts is None


def test_custom_configuration_values():
    r = Retrying(stop_max_attempt_number=3, stop_max_delay=5000,
                 wait_fixed=2000, wait_random_min=100, wait_random_max=1000,
                 retry_on_exception=_retry_if_exception_of_type(IOError),
                 wrap_exception=True,
                 before_attempts=lambda x: None,
                 after_attempts=lambda x: None)
    assert r._stop_max_attempt_number == 3
    assert r._stop_max_delay == 5000
    assert r._wait_fixed == 2000
    assert r._wait_random_min == 100
    assert r._wait_random_max == 1000
    assert r._wrap_exception is True
    assert r._before_attempts is not None
    assert r._after_attempts is not None


def test_configs_equivalent_same_parameters():
    a = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    b = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    assert retry_configs_equivalent(a, b)
    assert retry_configs_equivalent(a, a)


def test_configs_not_equivalent_different_stop_or_wait():
    base = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    assert not retry_configs_equivalent(
        base, Retrying(stop_max_attempt_number=4, wait_fixed=1000))
    assert not retry_configs_equivalent(
        base, Retrying(stop_max_attempt_number=3, wait_fixed=2000))


def test_configs_equivalent_custom_funcs():
    stop = lambda attempts, delay: attempts >= 3
    wait = lambda attempts, delay: 10 * attempts
    a = Retrying(stop_func=stop, wait_func=wait)
    b = Retrying(stop_func=stop, wait_func=wait)
    assert retry_configs_equivalent(a, b)
    c = Retrying(stop_func=stop, wait_func=lambda a_, d: 11 * a_)
    assert not retry_configs_equivalent(a, c)


def test_configs_equivalent_random_strategies():
    a = Retrying(wait_random_min=100, wait_random_max=200)
    b = Retrying(wait_random_min=100, wait_random_max=200)
    assert retry_configs_equivalent(a, b)


def test_retrying_call_direct_with_args():
    r = Retrying(stop_max_attempt_number=5,
                 wait_exponential_multiplier=1,
                 wait_exponential_max=10,
                 retry_on_exception=_retry_if_exception_of_type(IOError))
    state = {"n": 0}

    def flaky(a, b=0):
        state["n"] += 1
        if state["n"] < 2:
            raise IOError("retry me")
        return a + b

    assert r.call(flaky, 3, b=4) == 7


def test_version_exposed():
    assert isinstance(__version__, str)
    assert __version__
