"""Typical test cases for the retrying toolkit (contracts C1-C12).

Timing-sensitive tests use a fake clock injected into ``retrying.time``
so the suite is deterministic and runs without real sleeps.
"""

import pytest

import retrying as R
from retrying import (retry, Retrying, RetryError, Attempt,
                      _retry_if_exception_of_type)


class FakeTime(object):
    """Deterministic millisecond clock; sleep advances it instantly."""

    def __init__(self):
        self.now_ms = 0.0
        self.sleeps = []

    def time(self):
        return self.now_ms / 1000.0

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now_ms += seconds * 1000.0


@pytest.fixture
def clock(monkeypatch):
    fake = FakeTime()
    monkeypatch.setattr(R, "time", fake)
    return fake


# ---------------------------------------------------------------- C1
class TestDecoratorSyntax(object):

    def test_bare_decorator(self):
        @retry
        def add(a, b=0):
            """doc"""
            return a + b

        assert add(1, b=2) == 3
        assert add.__name__ == "add"
        assert add.__doc__ == "doc"

    def test_parameterized_decorator(self):
        @retry(stop_max_attempt_number=3, wait_fixed=0)
        def add(a, b=0):
            return a + b

        assert add(2, b=5) == 7

    def test_both_syntaxes_equivalent_config(self):
        @retry
        def bare():
            return 1

        @retry()
        def empty():
            return 1

        assert bare() == empty() == 1
        assert R.retry_configs_equivalent(bare.retry_config, empty.retry_config)
        assert bare.retry_config == Retrying()

    def test_kwargs_forwarded_to_retrying(self):
        calls = []

        @retry(stop_max_attempt_number=2, wait_fixed=0)
        def flaky():
            calls.append(1)
            raise IOError()

        with pytest.raises(IOError):
            flaky()
        assert len(calls) == 2


# ---------------------------------------------------------------- C2
class TestCallLoop(object):

    def test_success_first_attempt_returns_value(self):
        r = Retrying(stop_max_attempt_number=3)
        assert r.call(lambda a, b=0: a * b, 3, b=4) == 12

    def test_callbacks_fire_per_attempt_in_order(self):
        events = []

        def fn():
            events.append("call")
            raise IOError()

        r = Retrying(stop_max_attempt_number=3, wait_fixed=0,
                     before_attempts=lambda n: events.append(("before", n)),
                     after_attempts=lambda n: events.append(("after", n)))
        with pytest.raises(IOError):
            r.call(fn)
        assert events == [
            ("before", 1), "call", ("after", 1),
            ("before", 2), "call", ("after", 2),
            ("before", 3), "call", ("after", 3),
        ]

    def test_success_after_failures(self):
        results = iter([None, None, "ok"])

        r = Retrying(stop_max_attempt_number=5, wait_fixed=0,
                     retry_on_result=lambda v: v is None)
        assert r.call(lambda: next(results)) == "ok"


# ---------------------------------------------------------------- C3
class TestStopConditions(object):

    def test_stop_after_exact_attempt_number(self):
        calls = []

        def fn():
            calls.append(1)
            raise ValueError()

        with pytest.raises(ValueError):
            Retrying(stop_max_attempt_number=3, wait_fixed=0).call(fn)
        assert len(calls) == 3

    def test_stop_after_delay_uses_elapsed_ms(self, clock):
        calls = []

        def fn():
            calls.append(1)
            raise ValueError()

        # waits of 30ms: delays 0, 30, 60, 90, 120 -> stop on attempt 5
        with pytest.raises(ValueError):
            Retrying(stop_max_delay=100, wait_fixed=30).call(fn)
        assert len(calls) == 5

    def test_either_stop_condition_triggers(self, clock):
        calls = []

        def fn():
            calls.append(1)
            raise ValueError()

        with pytest.raises(ValueError):
            Retrying(stop_max_attempt_number=2, stop_max_delay=10000,
                     wait_fixed=0).call(fn)
        assert len(calls) == 2

    def test_no_stop_configured_keeps_retrying(self):
        calls = []

        def fn():
            calls.append(1)
            if len(calls) < 50:
                raise ValueError()
            return "done"

        assert Retrying(wait_fixed=0).call(fn) == "done"
        assert len(calls) == 50


# ---------------------------------------------------------------- C4
class TestStopOverrides(object):

    def test_stop_func_wins_over_builtin(self):
        calls = []

        def fn():
            calls.append(1)
            raise ValueError()

        with pytest.raises(ValueError):
            Retrying(stop_func=lambda a, d: a >= 2,
                     stop_max_attempt_number=99).call(fn)
        assert len(calls) == 2

    def test_stop_string_resolves(self):
        calls = []

        def fn():
            calls.append(1)
            raise ValueError()

        with pytest.raises(ValueError):
            Retrying(stop="stop_after_attempt",
                     stop_max_attempt_number=2).call(fn)
        assert len(calls) == 2


# ------------------------------------------------------------ C5/C6
class TestWaitStrategies(object):

    def test_no_wait_configured_is_zero(self):
        r = Retrying()
        assert r.wait(1, 0) == 0
        assert r.wait(10, 1000) == 0
        assert Retrying.no_sleep(1, 0) == 0

    def test_fixed_sleep(self):
        assert Retrying(wait_fixed=1000).fixed_sleep(3, 0) == 1000

    def test_random_sleep_bounds(self):
        r = Retrying(wait_random_min=100, wait_random_max=200)
        for _ in range(100):
            assert 100 <= r.random_sleep(1, 0) <= 200

    def test_random_sleep_reversed_bounds(self):
        r = Retrying(wait_random_min=200, wait_random_max=100)
        for _ in range(20):
            assert 100 <= r.random_sleep(1, 0) <= 200

    def test_incrementing_sleep_sequence_and_cap(self):
        r = Retrying(wait_incrementing_start=10,
                     wait_incrementing_increment=100,
                     wait_incrementing_max=150)
        assert [r.incrementing_sleep(n, 0) for n in (1, 2, 3, 4)] == \
            [10, 110, 150, 150]

    def test_exponential_sleep_and_cap(self):
        r = Retrying(wait_exponential_multiplier=1, wait_exponential_max=10000)
        assert r.exponential_sleep(1, 0) == 2
        assert r.exponential_sleep(3, 0) == 8
        assert r.exponential_sleep(10000, 0) == 10000  # overflow-safe

    def test_max_of_combined_strategies(self):
        r = Retrying(wait_fixed=50, wait_exponential_multiplier=100)
        assert r.wait(1, 0) == 200
        assert r.wait(2, 0) == 400

    def test_default_wait_values(self):
        r = Retrying()
        assert r._wait_fixed == 1000
        assert r._stop_max_attempt_number == 5
        assert r._stop_max_delay == 100
        assert r._wait_random_min == 0
        assert r._wait_random_max == 1000
        assert r._wait_incrementing_start == 0
        assert r._wait_incrementing_increment == 100
        assert r._wait_exponential_multiplier == 1
        assert r._wait_exponential_max == R.MAX_WAIT


# ---------------------------------------------------------------- C7
class TestJitter(object):

    def test_jitter_within_bounds(self, clock):
        def fn():
            raise IOError()

        with pytest.raises(IOError):
            Retrying(stop_max_attempt_number=4, wait_fixed=100,
                     wait_jitter_max=50).call(fn)
        assert len(clock.sleeps) == 3
        assert all(0.1 <= s <= 0.15 for s in clock.sleeps)

    def test_zero_jitter_adds_nothing(self, clock):
        def fn():
            raise IOError()

        with pytest.raises(IOError):
            Retrying(stop_max_attempt_number=3, wait_fixed=100).call(fn)
        assert clock.sleeps == [0.1, 0.1]


# ---------------------------------------------------------------- C8
class TestWaitOverrides(object):

    def test_wait_func_wins(self):
        r = Retrying(wait_func=lambda a, d: 7, wait_fixed=1000)
        assert r.wait(1, 0) == 7

    def test_wait_string_resolves(self):
        r = Retrying(wait="fixed_sleep", wait_fixed=42)
        assert r.wait(1, 0) == 42


# ---------------------------------------------------------------- C9
class TestExceptionHandling(object):

    def test_default_retries_all_exceptions(self):
        calls = []

        def fn():
            calls.append(1)
            raise RuntimeError()

        with pytest.raises(RuntimeError):
            Retrying(stop_max_attempt_number=3, wait_fixed=0).call(fn)
        assert len(calls) == 3

    def test_non_matching_exception_raised_immediately(self):
        calls = []

        def fn():
            calls.append(1)
            raise ValueError("no retry")

        with pytest.raises(ValueError, match="no retry"):
            Retrying(stop_max_attempt_number=5,
                     retry_on_exception=_retry_if_exception_of_type(IOError)
                     ).call(fn)
        assert len(calls) == 1

    def test_matching_exception_retried(self):
        calls = []

        def fn():
            calls.append(1)
            raise IOError("retry me")

        with pytest.raises(IOError, match="retry me"):
            Retrying(stop_max_attempt_number=3,
                     retry_on_exception=(IOError,)).call(fn)
        assert len(calls) == 3

    def test_custom_predicate_mixed_types(self):
        calls = []

        def fn():
            calls.append(1)
            raise ValueError()

        with pytest.raises(ValueError):
            Retrying(stop_max_attempt_number=3, wait_fixed=0,
                     retry_on_exception=lambda e: isinstance(
                         e, (IOError, ValueError))).call(fn)
        assert len(calls) == 3

    def test_original_traceback_preserved(self):
        def fn():
            raise ValueError("original")

        try:
            Retrying(stop_max_attempt_number=2, wait_fixed=0).call(fn)
        except ValueError:
            import sys
            tb = sys.exc_info()[2]
            frames = []
            while tb is not None:
                frames.append(tb.tb_frame.f_code.co_name)
                tb = tb.tb_next
            assert "fn" in frames
        else:
            pytest.fail("expected ValueError")


# ---------------------------------------------------------------- C10
class TestAttemptAndRetryError(object):

    def test_success_attempt_get(self):
        a = Attempt("success", 1, False)
        assert a.get() == "success"
        assert repr(a) == "Attempts: 1, Value: success"

    def test_exception_attempt_reraises_original(self):
        err = ValueError("test")
        a = Attempt((ValueError, err, None), 1, True)
        with pytest.raises(ValueError) as excinfo:
            a.get()
        assert excinfo.value is err

    def test_wrap_exception_raises_retry_error(self):
        a = Attempt((ValueError, ValueError("test"), None), 1, True)
        with pytest.raises(RetryError) as excinfo:
            a.get(wrap_exception=True)
        assert excinfo.value.last_attempt is a
        assert str(excinfo.value).startswith("RetryError[Attempts: 1, Error:")

    def test_repr_handles_none_traceback(self):
        a = Attempt((ValueError, ValueError("x"), None), 2, True)
        assert repr(a).startswith("Attempts: 2, Error:")

    def test_retry_error_context(self):
        last = Attempt((IOError, IOError("boom"), None), 3, True)
        e = RetryError(last)
        assert e.last_attempt.attempt_number == 3
        assert "Attempts: 3" in str(e)

    def test_exhaustion_with_wrap_exception(self):
        def fn():
            raise IOError("boom")

        with pytest.raises(RetryError) as excinfo:
            Retrying(stop_max_attempt_number=2, wait_fixed=0,
                     wrap_exception=True).call(fn)
        last = excinfo.value.last_attempt
        assert last.has_exception
        assert isinstance(last.value[1], IOError)


# ---------------------------------------------------------------- C11
class TestResultVerification(object):

    def test_none_result_retried_then_retry_error(self):
        calls = []

        def fn():
            calls.append(1)
            return None

        with pytest.raises(RetryError) as excinfo:
            Retrying(stop_max_attempt_number=3, wait_fixed=0,
                     retry_on_result=lambda v: v is None).call(fn)
        assert len(calls) == 3
        last = excinfo.value.last_attempt
        assert last.attempt_number == 3
        assert not last.has_exception
        assert last.get() is None

    def test_default_never_retries_results(self):
        calls = []

        def fn():
            calls.append(1)
            return None

        assert Retrying(stop_max_attempt_number=3).call(fn) is None
        assert len(calls) == 1

    def test_always_and_never_reject_presets(self):
        assert Retrying.never_reject(None) is False
        assert Retrying.always_reject(None) is True
        calls = []

        def fn():
            calls.append(1)
            return "ok"

        with pytest.raises(RetryError):
            Retrying(stop_max_attempt_number=2, wait_fixed=0,
                     retry_on_result=Retrying.always_reject).call(fn)
        assert len(calls) == 2

    def test_should_reject_dispatch(self):
        r = Retrying(retry_on_exception=lambda e: isinstance(e, IOError),
                     retry_on_result=lambda v: v is None)
        assert r.should_reject(Attempt((IOError, IOError(), None), 1, True))
        assert not r.should_reject(
            Attempt((ValueError, ValueError(), None), 1, True))
        assert r.should_reject(Attempt(None, 1, False))
        assert not r.should_reject(Attempt("ok", 1, False))


# ---------------------------------------------------------------- C12
class TestConfigEquivalenceAndApi(object):

    def test_equivalent_configs(self):
        a = Retrying(stop_max_attempt_number=3, wait_fixed=100)
        b = Retrying(stop_max_attempt_number=3, wait_fixed=100)
        assert R.retry_configs_equivalent(a, b)
        assert a == b

    def test_different_configs(self):
        assert not R.retry_configs_equivalent(
            Retrying(stop_max_attempt_number=3),
            Retrying(stop_max_attempt_number=4))
        assert Retrying(stop_max_attempt_number=3) != Retrying(wait_fixed=100)
        assert Retrying() != "not a retrying"

    def test_dict_configs(self):
        assert R.retry_configs_equivalent({"wait_fixed": 100},
                                          {"wait_fixed": 100})
        assert not R.retry_configs_equivalent({"wait_fixed": 100},
                                              {"wait_fixed": 200})

    def test_named_strategy_equivalence(self):
        assert Retrying(stop="stop_after_attempt") == \
            Retrying(stop="stop_after_attempt")
        assert Retrying(wait="fixed_sleep") == Retrying(wait="fixed_sleep")

    def test_custom_stop_func_identity(self):
        f = lambda a, d: a >= 2
        assert Retrying(stop_func=f) == Retrying(stop_func=f)
        assert Retrying(stop_func=f) != Retrying()

    def test_public_api_surface(self):
        for name in ("retry", "Retrying", "RetryError", "Attempt",
                     "_retry_if_exception_of_type", "__version__",
                     "retry_configs_equivalent", "MAX_WAIT"):
            assert hasattr(R, name)
        assert isinstance(R.__version__, str)
