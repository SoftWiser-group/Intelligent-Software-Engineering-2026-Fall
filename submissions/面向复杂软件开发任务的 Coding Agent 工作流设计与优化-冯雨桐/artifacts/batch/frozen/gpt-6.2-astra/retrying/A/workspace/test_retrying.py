"""Deterministic tests for the public API. No network or real sleeps required."""

import unittest
from unittest.mock import Mock, call, patch

from retrying import Attempt, Retrying, RetryError, _retry_if_exception_of_type, retry


class RetryTests(unittest.TestCase):
    def setUp(self):
        sleeper = patch("retrying.time.sleep")
        self.sleep = sleeper.start()
        self.addCleanup(sleeper.stop)

    def test_bare_and_empty_decorators(self):
        for decorate in (retry, retry()):
            events = Mock(side_effect=[IOError(), IOError(), "ok"])

            @decorate
            def read(key, *, refresh):
                return events(key, refresh=refresh)

            self.assertEqual(read.__name__, "read")
            self.assertEqual(read(5, refresh=False), "ok")
            self.assertEqual(events.call_args_list, [call(5, refresh=False)] * 3)
        self.assertEqual(self.sleep.call_args_list, [call(0)] * 4)

    def test_attempt_limit_and_fixed_wait(self):
        error = ValueError("invalid")
        target = Mock(side_effect=error)
        wrapped = retry(stop_max_attempt_number=3, wait_fixed=1000)(target)
        with self.assertRaises(ValueError) as caught:
            wrapped()
        self.assertIs(caught.exception, error)
        self.assertEqual(target.call_count, 3)
        self.assertEqual(self.sleep.call_args_list, [call(1), call(1)])

    def test_positional_named_strategies(self):
        @retry("stop_after_attempt", "fixed_sleep", 2)
        def fail():
            raise IOError()

        with self.assertRaises(IOError):
            fail()
        self.sleep.assert_called_once_with(1)

    def test_delay_stop_with_monotonic_clock(self):
        policy = Retrying(stop_max_delay=100, stop_max_attempt_number=10, wait_fixed=20)
        target = Mock(side_effect=IOError())
        with patch("retrying.time.monotonic_ns", side_effect=[0, 99_000_000, 100_000_000]):
            with self.assertRaises(IOError):
                policy.call(target)
        self.assertEqual(target.call_count, 2)
        self.sleep.assert_called_once_with(0.02)

    def test_custom_strategies_take_priority(self):
        stop = Mock(side_effect=[False, True])
        wait = Mock(return_value=250)
        policy = Retrying(stop="stop_after_delay", stop_func=stop, stop_max_attempt_number=1,
                          wait="fixed_sleep", wait_fixed=1, wait_func=wait,
                          retry_on_result=Retrying.always_reject)
        with patch("retrying.time.monotonic_ns", side_effect=[0, 4_000_000, 260_000_000]):
            with self.assertRaises(RetryError) as failure:
                policy.call(lambda: None)
        self.assertEqual(stop.call_args_list, [call(1, 4), call(2, 260)])
        wait.assert_called_once_with(1, 4)
        self.sleep.assert_called_once_with(0.25)
        self.assertEqual(failure.exception.last_attempt.attempt_number, 2)

    def test_combined_waits_and_caps(self):
        policy = Retrying(wait_fixed=5, wait_incrementing_start=3, wait_incrementing_increment=4,
                          wait_incrementing_max=8, wait_exponential_multiplier=2, wait_exponential_max=10)
        self.assertEqual([policy.wait(n, 0) for n in range(1, 5)], [5, 8, 10, 10])
        self.assertEqual(policy.incrementing_sleep(3, 0), 8)
        self.assertEqual(policy.exponential_sleep(10000, 0), 10)

    def test_random_wait_and_jitter(self):
        policy = Retrying(stop_max_attempt_number=2, wait_random_min=5, wait_random_max=9,
                          wait_jitter_max=4)
        with patch("retrying.random.randint", return_value=9) as randint:
            with patch("retrying.random.uniform", return_value=3) as jitter:
                self.assertEqual(policy.call(Mock(side_effect=[IOError(), 1])), 1)
        randint.assert_called_once_with(5, 9)
        jitter.assert_called_once_with(0, 4)
        self.sleep.assert_called_once_with(0.012)

    def test_filter_forms_and_unmatched_error(self):
        for predicate in (IOError, (IOError,), _retry_if_exception_of_type(IOError),
                          lambda exc: isinstance(exc, IOError)):
            target = Mock(side_effect=[FileNotFoundError(), ValueError("bad")])
            policy = Retrying(retry_on_exception=predicate, stop_max_attempt_number=3)
            with self.assertRaisesRegex(ValueError, "bad"):
                policy.call(target)
            self.assertEqual(target.call_count, 2)

    def test_wrapped_exception_traceback(self):
        error = ValueError("broken")

        def fail():
            raise error

        with self.assertRaises(RetryError) as caught:
            Retrying(stop_max_attempt_number=2, wrap_exception=True).call(fail)
        attempt = caught.exception.last_attempt
        self.assertEqual(attempt.attempt_number, 2)
        self.assertIs(caught.exception.__cause__, error)
        self.assertIs(attempt.value[1], error)
        self.assertIn("in fail", str(caught.exception))
        with self.assertRaises(ValueError) as original:
            attempt.get()
        self.assertIs(original.exception, error)

    def test_attempt_and_result_exhaustion(self):
        attempt = Attempt("pending", 1, False)
        self.assertEqual(attempt.get(True), "pending")
        self.assertEqual(repr(attempt), "Attempts: 1, Value: pending")
        policy = Retrying(retry_on_result=lambda value: value is None, stop_max_attempt_number=2)
        with self.assertRaises(RetryError) as caught:
            policy.call(lambda: None)
        self.assertEqual(str(caught.exception), "RetryError[Attempts: 2, Value: None]")
        self.assertIsNone(caught.exception.last_attempt.get())
        self.assertEqual(policy.call(next, iter([None, 0])), 0)

    def test_hook_order(self):
        events = Mock()
        events.target.side_effect = [IOError(), 42]
        policy = Retrying(before_attempts=events.before, after_attempts=events.after,
                          stop_max_attempt_number=2)
        self.assertEqual(policy.call(events.target), 42)
        self.assertEqual(events.mock_calls, [call.before(1), call.target(), call.after(1),
                                             call.before(2), call.target(), call.after(2)])

    def test_control_exceptions_propagate(self):
        policy = Retrying(stop_max_attempt_number=3, wrap_exception=True)
        with self.assertRaises(KeyboardInterrupt):
            policy.call(Mock(side_effect=KeyboardInterrupt()))
        self.sleep.assert_not_called()

    def test_configuration_comparison(self):
        options = dict(stop_max_delay=10, wait_fixed=2, retry_on_exception=(IOError,))
        self.assertEqual(Retrying(**options), Retrying(**options))
        for changed in (dict(stop_max_delay=11), dict(wait_fixed=1), dict(wait_jitter_max=2),
                        dict(wait_func=lambda n, ms: 2), dict(retry_on_exception=ValueError)):
            self.assertNotEqual(Retrying(**options), Retrying(**(options | changed)))
        self.assertNotEqual(Retrying(), Retrying(stop_max_attempt_number=5))
        self.assertEqual(Retrying(stop="stop_after_attempt"), Retrying(stop_max_attempt_number=5))


if __name__ == "__main__":
    unittest.main()
