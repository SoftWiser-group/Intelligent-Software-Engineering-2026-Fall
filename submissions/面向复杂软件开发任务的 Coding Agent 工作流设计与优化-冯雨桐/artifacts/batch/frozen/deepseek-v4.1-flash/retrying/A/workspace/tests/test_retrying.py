"""Focused tests for the Retrying public API."""

import pytest

import retrying
from retrying import (
    Attempt,
    RetryError,
    Retrying,
    _retry_if_exception_of_type,
    retry,
)


def test_retry_decorator_bare():
    calls = []

    @retry
    def succeed():
        calls.append(1)
        return "value"

    assert succeed() == "value"
    assert calls == [1]
    assert succeed.__name__ == "succeed"


def test_retry_decorator_with_arguments():
    calls = []

    @retry(stop_max_attempt_number=3, wait_fixed=0)
    def eventually_succeeds():
        calls.append(1)
        if len(calls) < 3:
            raise IOError("temporary")
        return "value"

    assert eventually_succeeds() == "value"
    assert len(calls) == 3


def test_retry_decorator_raises_retry_error():
    calls = []

    @retry(stop_max_attempt_number=3, wait_fixed=0)
    def always_fails():
        calls.append(1)
        raise ValueError("nope")

    with pytest.raises(RetryError) as error:
        always_fails()

    assert len(calls) == 3
    assert error.value.last_attempt.attempt_number == 3
    assert isinstance(error.value.last_attempt.value[1], ValueError)


def test_specific_exception_type_is_retried():
    calls = []

    def operation():
        calls.append(1)
        if len(calls) < 2:
            raise IOError("temporary")
        return "ok"

    result = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=0,
        retry_on_exception=_retry_if_exception_of_type(IOError),
    ).call(operation)

    assert result == "ok"
    assert len(calls) == 2


def test_non_matching_exception_is_not_retried():
    calls = []

    def operation():
        calls.append(1)
        raise ValueError("permanent")

    retrying_object = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=0,
        retry_on_exception=_retry_if_exception_of_type(IOError),
    )

    with pytest.raises(ValueError):
        retrying_object.call(operation)
    assert len(calls) == 1


def test_tuple_of_exception_types():
    calls = []

    def operation():
        calls.append(1)
        if len(calls) == 1:
            raise IOError("first")
        if len(calls) == 2:
            raise ValueError("second")
        return "done"

    result = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=0,
        retry_on_exception=(IOError, ValueError),
    ).call(operation)

    assert result == "done"
    assert len(calls) == 3


def test_wrap_exception():
    def operation():
        raise ValueError("wrapped")

    with pytest.raises(RetryError) as error:
        Retrying(
            stop_max_attempt_number=1,
            wrap_exception=True,
        ).call(operation)

    assert isinstance(error.value.last_attempt.value[1], ValueError)


def test_retry_on_result():
    calls = []

    def operation():
        calls.append(1)
        if len(calls) < 3:
            return None
        return "present"

    result = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=0,
        retry_on_result=lambda value: value is None,
    ).call(operation)

    assert result == "present"
    assert len(calls) == 3


def test_rejected_result_is_returned_when_stopping():
    result = Retrying(
        stop_max_attempt_number=2,
        wait_fixed=0,
        retry_on_result=Retrying.always_reject,
    ).call(lambda: "last-value")

    assert result == "last-value"


def test_never_reject_returns_immediately():
    calls = []

    def operation():
        calls.append(1)
        return "first"

    result = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=0,
        retry_on_result=Retrying.never_reject,
    ).call(operation)

    assert result == "first"
    assert calls == [1]


def test_stop_after_attempt():
    retrying_object = Retrying(stop_max_attempt_number=3)
    assert retrying_object.stop_after_attempt(2, 0) is False
    assert retrying_object.stop_after_attempt(3, 0) is True


def test_stop_after_delay():
    retrying_object = Retrying(stop_max_delay=100)
    assert retrying_object.stop_after_delay(1, 99) is False
    assert retrying_object.stop_after_delay(1, 100) is True


def test_custom_stop_and_wait_functions():
    attempts = []
    waits = []

    def stop(attempt_number, delay):
        return attempt_number >= 2

    def wait(attempt_number, delay):
        waits.append((attempt_number, delay))
        return 0

    def operation():
        attempts.append(1)
        raise RuntimeError("bad")

    with pytest.raises(RetryError):
        Retrying(stop_func=stop, wait_func=wait).call(operation)

    assert len(attempts) == 2
    assert len(waits) == 1
    assert waits[0][0] == 1


def test_named_stop_and_wait_strategies():
    attempts = []

    def operation():
        attempts.append(1)
        raise RuntimeError("bad")

    with pytest.raises(RetryError):
        Retrying(
            stop="stop_after_attempt",
            stop_max_attempt_number=2,
            wait="fixed_sleep",
            wait_fixed=0,
        ).call(operation)

    assert len(attempts) == 2


def test_fixed_sleep():
    assert Retrying(wait_fixed=123).fixed_sleep(5, 0) == 123


def test_incrementing_sleep():
    retrying_object = Retrying(
        wait_incrementing_start=100,
        wait_incrementing_increment=50,
        wait_incrementing_max=250,
    )
    assert retrying_object.incrementing_sleep(1, 0) == 100
    assert retrying_object.incrementing_sleep(2, 0) == 150
    assert retrying_object.incrementing_sleep(4, 0) == 250
    assert retrying_object.incrementing_sleep(10, 0) == 250


def test_exponential_sleep():
    retrying_object = Retrying(
        wait_exponential_multiplier=10,
        wait_exponential_max=50,
    )
    assert retrying_object.exponential_sleep(1, 0) == 20
    assert retrying_object.exponential_sleep(2, 0) == 40
    assert retrying_object.exponential_sleep(3, 0) == 50


def test_random_sleep(monkeypatch):
    monkeypatch.setattr(retrying.random, "randint", lambda low, high: high)
    assert Retrying(wait_random_min=5, wait_random_max=9).random_sleep(1, 0) == 9


def test_wait_strategies_use_largest_delay():
    retrying_object = Retrying(
        wait_fixed=10,
        wait_incrementing_start=20,
        wait_incrementing_increment=0,
        wait_exponential_multiplier=1,
        wait_exponential_max=100,
    )
    assert retrying_object.wait(3, 0) == 20


def test_jitter_is_added(monkeypatch):
    sleeps = []
    monkeypatch.setattr(retrying.time, "sleep", lambda seconds: sleeps.append(seconds))
    monkeypatch.setattr(retrying.random, "uniform", lambda low, high: 7)

    def operation():
        raise RuntimeError("temporary")

    with pytest.raises(RetryError):
        Retrying(
            stop_max_attempt_number=2,
            wait_fixed=10,
            wait_jitter_max=100,
        ).call(operation)

    assert sleeps == [17 / 1000.0]


def test_stop_max_delay_uses_elapsed_time(monkeypatch):
    clock = [0.0]
    attempts = []

    monkeypatch.setattr(retrying.time, "time", lambda: clock[0])

    def sleep(seconds):
        clock[0] += seconds

    monkeypatch.setattr(retrying.time, "sleep", sleep)

    def operation():
        attempts.append(1)
        raise RuntimeError("temporary")

    with pytest.raises(RetryError) as error:
        Retrying(
            stop_max_delay=100,
            wait_fixed=50,
        ).call(operation)

    assert len(attempts) == 3
    assert error.value.last_attempt.attempt_number == 3


def test_callbacks_run_in_pairs():
    events = []

    @retry(
        stop_max_attempt_number=3,
        wait_fixed=0,
        before_attempts=lambda number: events.append(("before", number)),
        after_attempts=lambda number: events.append(("after", number)),
    )
    def always_fails():
        raise RuntimeError("bad")

    with pytest.raises(RetryError):
        always_fails()

    assert events == [
        ("before", 1),
        ("after", 1),
        ("before", 2),
        ("after", 2),
        ("before", 3),
        ("after", 3),
    ]


def test_attempt_success_and_exception():
    assert Attempt("value", 1, False).get() == "value"

    with pytest.raises(ValueError):
        Attempt((ValueError, ValueError("test"), None), 1, True).get()

    with pytest.raises(RetryError):
        Attempt((ValueError, ValueError("test"), None), 1, True).get(
            wrap_exception=True
        )


def test_attempt_repr():
    assert repr(Attempt("value", 2, False)) == "Attempts: 2, Value: value"
    assert repr(Attempt((ValueError, ValueError("x"), None), 2, True)).startswith(
        "Attempts: 2, Error:\n"
    )


def test_retry_error_information():
    attempt = Attempt("value", 4, False)
    error = RetryError(attempt)
    assert error.last_attempt is attempt
    assert str(error) == "RetryError[Attempts: 4, Value: value]"


def test_no_sleep():
    assert Retrying.no_sleep(1, 0) == 0


def test_public_exports_and_version():
    assert retrying.__version__
    assert retrying.MAX_WAIT == 1073741823
    for name in ("retry", "Retrying", "RetryError", "Attempt"):
        assert hasattr(retrying, name)
