"""Regression tests for the public retrying API."""

import pytest

import retrying as retrying_module
from retrying import (
    Attempt,
    RetryError,
    Retrying,
    _retry_if_exception_of_type,
    equivalent,
    retry,
)


def test_decorator_supports_bare_and_configured_forms():
    @retry
    def bare():
        return "bare"

    @retry(stop_max_attempt_number=3, wait_fixed=0)
    def configured():
        return "configured"

    assert bare() == "bare"
    assert configured() == "configured"
    assert bare.__name__ == "bare"
    assert configured.__name__ == "configured"


def test_stop_selection_and_predicates():
    custom = lambda attempts, delay: attempts > 10
    assert Retrying(stop_func=custom).stop is custom
    named = Retrying(stop="stop_after_attempt", stop_max_attempt_number=2)
    assert named.stop(2, 0) is True
    default = Retrying()
    assert default.stop(1000, 100000) is False

    policy = Retrying(stop_max_attempt_number=3, stop_max_delay=100)
    assert policy.stop_after_attempt(2, 0) is False
    assert policy.stop_after_attempt(3, 0) is True
    assert policy.stop_after_delay(1, 99) is False
    assert policy.stop_after_delay(1, 100) is True


def test_exception_policy_tuple_callable_and_propagation():
    tuple_policy = Retrying(retry_on_exception=(IOError, ValueError))
    assert tuple_policy.should_reject(
        Attempt((IOError, IOError("io"), None), 1, True)
    )
    assert not tuple_policy.should_reject(
        Attempt((TypeError, TypeError("type"), None), 1, True)
    )
    assert _retry_if_exception_of_type(ValueError)(ValueError("value"))

    custom_policy = Retrying(retry_on_exception=lambda exc: exc.args == ("yes",))
    assert custom_policy.should_reject(
        Attempt((ValueError, ValueError("yes"), None), 1, True)
    )

    calls = []

    def raise_type_error():
        calls.append(1)
        raise TypeError("not retryable")

    with pytest.raises(TypeError, match="not retryable"):
        tuple_policy.call(raise_type_error)
    assert len(calls) == 1


def test_attempt_get_success_original_and_wrapped_exception():
    assert Attempt("value", 1, False).get() == "value"

    with pytest.raises(ValueError, match="failure"):
        Attempt((ValueError, ValueError("failure"), None), 2, True).get()

    with pytest.raises(RetryError) as caught:
        Attempt(
            (ValueError, ValueError("failure"), None), 2, True
        ).get(wrap_exception=True)
    assert caught.value.last_attempt.attempt_number == 2


def test_call_returns_success_and_raises_after_exhaustion():
    assert Retrying(
        stop_max_attempt_number=3, wait_fixed=0
    ).call(lambda: "success") == "success"

    attempts = []

    def fail():
        attempts.append(1)
        raise RuntimeError("last failure")

    with pytest.raises(RuntimeError, match="last failure"):
        Retrying(stop_max_attempt_number=2, wait_fixed=0).call(fail)
    assert len(attempts) == 2

    with pytest.raises(RetryError) as caught:
        Retrying(
            stop_max_attempt_number=2, wait_fixed=0, wrap_exception=True
        ).call(fail)
    assert caught.value.last_attempt.attempt_number == 2


def test_result_policy_and_callbacks_receive_attempt_numbers():
    attempts = []

    def returns_none():
        attempts.append(1)
        return None

    with pytest.raises(RetryError) as caught:
        Retrying(
            stop_max_attempt_number=3,
            wait_fixed=0,
            retry_on_result=lambda result: result is None,
        ).call(returns_none)
    assert len(attempts) == 3
    assert caught.value.last_attempt.attempt_number == 3

    events = []

    def fail():
        raise RuntimeError("failure")

    with pytest.raises(RuntimeError):
        Retrying(
            stop_max_attempt_number=2,
            wait_fixed=0,
            before_attempts=lambda number: events.append(("before", number)),
            after_attempts=lambda number: events.append(("after", number)),
        ).call(fail)
    assert events == [
        ("before", 1), ("after", 1),
        ("before", 2), ("after", 2),
    ]


def test_wait_strategies_and_jitter_are_used():
    assert Retrying(wait_fixed=42).fixed_sleep(1, 0) == 42
    assert 10 <= Retrying(
        wait_random_min=10, wait_random_max=20
    ).random_sleep(1, 0) <= 20

    incrementing = Retrying(
        wait_incrementing_start=100,
        wait_incrementing_increment=50,
        wait_incrementing_max=180,
    )
    assert [incrementing.incrementing_sleep(n, 0) for n in (1, 2, 3)] == [
        100, 150, 180
    ]

    exponential = Retrying(
        wait_exponential_multiplier=100, wait_exponential_max=300
    )
    assert [exponential.exponential_sleep(n, 0) for n in (1, 2, 3)] == [
        200, 300, 300
    ]

    sleeps = []
    attempts = []

    def fail():
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("retry once")
        return "done"

    original_sleep = retrying_module.time.sleep
    original_randint = retrying_module.random.randint
    try:
        retrying_module.time.sleep = sleeps.append
        retrying_module.random.randint = lambda low, high: high
        result = Retrying(
            stop_max_attempt_number=2,
            wait_fixed=100,
            wait_jitter_max=20,
        ).call(fail)
    finally:
        retrying_module.time.sleep = original_sleep
        retrying_module.random.randint = original_randint

    assert result == "done"
    assert sleeps == [0.12]


def test_configuration_equivalence_is_structural():
    assert Retrying() == Retrying()
    assert Retrying(
        stop_max_attempt_number=3, wait_fixed=1
    ) == Retrying(stop_max_attempt_number=3, wait_fixed=1)
    assert Retrying(
        stop_max_attempt_number=3, wait_fixed=1
    ) != Retrying(stop_max_attempt_number=4, wait_fixed=1)
    assert Retrying(
        stop_max_attempt_number=3
    ) != Retrying(stop_max_attempt_number=3, stop_max_delay=100)

    # Named built-in strategies normalize to keyword configurations.
    assert Retrying(
        stop="stop_after_attempt",
        stop_max_attempt_number=3,
        wait="fixed_sleep",
        wait_fixed=1,
    ) == Retrying(stop_max_attempt_number=3, wait_fixed=1)
    assert Retrying(
        wait="random_sleep", wait_random_min=5, wait_random_max=10
    ) == Retrying(wait_random_min=5, wait_random_max=10)
    assert Retrying(
        wait="incrementing_sleep",
        wait_incrementing_start=1,
        wait_incrementing_increment=2,
        wait_incrementing_max=3,
    ) == Retrying(
        wait_incrementing_start=1,
        wait_incrementing_increment=2,
        wait_incrementing_max=3,
    )
    assert Retrying(
        wait="exponential_sleep",
        wait_exponential_multiplier=2,
        wait_exponential_max=3,
    ) == Retrying(
        wait_exponential_multiplier=2, wait_exponential_max=3
    )
    assert Retrying(wait="no_sleep") == Retrying()

    # Policies, wrapping, jitter, and callbacks participate in equality.
    assert Retrying(
        retry_on_exception=(IOError, ValueError)
    ) == Retrying(retry_on_exception=(ValueError, IOError))
    assert Retrying(
        retry_on_exception=(IOError,)
    ) != Retrying(retry_on_exception=(ValueError,))
    exception_policy = lambda exception: True
    assert Retrying(
        retry_on_exception=exception_policy
    ) == Retrying(retry_on_exception=exception_policy)
    assert Retrying(
        retry_on_exception=exception_policy
    ) != Retrying(retry_on_exception=lambda exception: True)
    assert Retrying(
        retry_on_result=Retrying.never_reject
    ) == Retrying()
    assert Retrying(wrap_exception=True) != Retrying()
    assert Retrying(wait_jitter_max=5) != Retrying()
    before = lambda number: None
    assert Retrying(
        before_attempts=before
    ) == Retrying(before_attempts=before)
    assert Retrying(
        before_attempts=before
    ) != Retrying(before_attempts=lambda number: None)

    first = Retrying(stop_max_attempt_number=3, wait_fixed=1)
    second = Retrying(stop_max_attempt_number=3, wait_fixed=1)
    assert equivalent(first, second)
    assert not equivalent(first, Retrying(stop_max_attempt_number=4))
    assert not equivalent(first, object())


def test_after_attempts_runs_after_every_attempt():
    events = []
    calls = []

    def fails_once_then_succeeds():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("transient")
        return "done"

    result = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=0,
        before_attempts=lambda number: events.append(("before", number)),
        after_attempts=lambda number: events.append(("after", number)),
    ).call(fails_once_then_succeeds)

    assert result == "done"
    assert events == [
        ("before", 1), ("after", 1),
        ("before", 2), ("after", 2),
    ]

    success_events = []
    assert Retrying(
        stop_max_attempt_number=1,
        wait_fixed=0,
        before_attempts=lambda number: success_events.append(
            ("before", number)
        ),
        after_attempts=lambda number: success_events.append(
            ("after", number)
        ),
    ).call(lambda: "ok") == "ok"
    assert success_events == [("before", 1), ("after", 1)]


def test_after_attempts_exceptions_propagate():
    class CallbackError(Exception):
        pass

    def raise_callback_error(attempt_number):
        raise CallbackError("after callback failed")

    with pytest.raises(CallbackError, match="after callback failed"):
        Retrying(
            stop_max_attempt_number=3,
            wait_fixed=0,
            after_attempts=raise_callback_error,
        ).call(lambda: "ok")


def test_setup_verify_command_runs_functional_checks():
    import subprocess
    import sys
    from pathlib import Path

    project_root = Path(__file__).resolve().parents[1]
    completed = subprocess.run(
        [sys.executable, "setup.py", "verify"],
        cwd=str(project_root),
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr


def test_public_api_and_version():
    assert retrying_module.__version__ == "1.3.4"
    for name in (
        "retry",
        "Retrying",
        "RetryError",
        "Attempt",
        "_retry_if_exception_of_type",
        "equivalent",
        "__version__",
    ):
        assert hasattr(retrying_module, name)
