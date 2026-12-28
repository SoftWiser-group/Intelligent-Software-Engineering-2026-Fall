"""Exercise the public retry API with a clock-controlled execution path."""

import traceback
import unittest
from unittest.mock import Mock, call, patch

from retrying import MAX_WAIT, Attempt, Retrying, RetryError, retry
from retrying import _retry_if_exception_of_type


class DecoratorTests(unittest.TestCase):
    def test_bare_and_empty_decorators_retry_and_forward_arguments(self):
        for decorator in (retry, retry()):
            with self.subTest(decorator=decorator):
                outcomes = iter([IOError("transient"), "ok"])

                def target(value, *, fn):
                    """Keep the original metadata."""
                    result = next(outcomes)
                    if isinstance(result, Exception):
                        raise result
                    return value, fn, result

                decorated = decorator(target)
                self.assertEqual(decorated(42, fn=True), (42, True, "ok"))
                self.assertEqual(decorated.__name__, "target")
                self.assertEqual(decorated.__doc__, target.__doc__)
                self.assertIs(decorated.__wrapped__, target)

    def test_configured_decorator_attempts_three_times(self):
        target = Mock(side_effect=IOError("try again"))

        @retry(stop_max_attempt_number=3, wait_fixed=1000)
        def decorated():
            target()

        with patch("retrying.time.sleep") as sleep:
            with self.assertRaises(IOError):
                decorated()
        self.assertEqual(target.call_count, 3)
        self.assertEqual(sleep.call_args_list, [call(1.0), call(1.0)])

    def test_positional_policies_and_stacked_decorators(self):
        @retry("stop_after_attempt", "no_sleep", 2)
        @retry()
        def decorated():
            return "ok"

        self.assertEqual(decorated(), "ok")


class StopTests(unittest.TestCase):
    def test_bare_and_named_default_policies(self):
        self.assertFalse(Retrying().stop(20, 300))
        self.assertEqual(Retrying().wait(20, 300), 0)
        stop = Retrying("stop_after_attempt").stop
        self.assertFalse(stop(4, 500))
        self.assertTrue(stop(5, 0))
        stop = Retrying("stop_after_delay").stop
        self.assertFalse(stop(20, 99))
        self.assertTrue(stop(1, 100))

    def test_combined_stop_checks_either_limit(self):
        policy = Retrying(stop_max_attempt_number=3, stop_max_delay=200)
        self.assertTrue(policy.stop(3, 0))
        self.assertTrue(policy.stop(2, 200))
        self.assertFalse(policy.stop(2, 199))

    def test_delay_limit_measures_elapsed_time(self):
        policy = Retrying(stop_max_delay=125, wait_fixed=125)
        target = Mock(side_effect=ValueError("unavailable"))
        with patch("retrying.time.monotonic", side_effect=[0, 0, 0.125]):
            with patch("retrying.time.sleep") as sleep:
                with self.assertRaises(ValueError):
                    policy.call(target)
        self.assertEqual(target.call_count, 2)
        sleep.assert_called_once_with(0.125)

    def test_custom_policies_override_names_and_limits(self):
        stop = Mock(side_effect=[False, True])
        wait = Mock(return_value=25)
        policy = Retrying(stop="stop_after_attempt", wait="fixed_sleep",
                          stop_max_attempt_number=1, wait_fixed=1000,
                          stop_func=stop, wait_func=wait)
        target = Mock(side_effect=ValueError("unavailable"))
        with patch("retrying.time.monotonic", side_effect=[1, 1.125, 1.25]):
            with patch("retrying.time.sleep") as sleep:
                with self.assertRaises(ValueError):
                    policy.call(target)
        self.assertEqual(stop.call_args_list, [call(1, 125), call(2, 250)])
        wait.assert_called_once_with(1, 125)
        sleep.assert_called_once_with(0.025)


class WaitTests(unittest.TestCase):
    def test_fixed_and_random_waits(self):
        self.assertEqual(Retrying(wait="fixed_sleep").wait(1, 0), 1000)
        self.assertEqual(Retrying(wait_fixed=50).wait(2, 0), 50)
        with patch("retrying.random.randint", return_value=75) as draw:
            self.assertEqual(Retrying(wait_random_min=25, wait_random_max=75).wait(1, 0), 75)
        draw.assert_called_once_with(25, 75)

    def test_incrementing_wait_start_increment_cap_and_floor(self):
        policy = Retrying(wait_incrementing_start=25, wait_incrementing_increment=10,
                          wait_incrementing_max=50)
        self.assertEqual([policy.wait(i, 0) for i in range(1, 5)], [25, 35, 45, 50])
        policy = Retrying(wait_incrementing_start=5, wait_incrementing_increment=-10)
        self.assertEqual(policy.wait(2, 0), 0)

    def test_exponential_wait_doubles_until_cap(self):
        policy = Retrying(wait_exponential_multiplier=10, wait_exponential_max=50)
        self.assertEqual([policy.wait(i, 0) for i in range(1, 5)], [20, 40, 50, 50])
        self.assertEqual(Retrying().exponential_sleep(10**9, 0), MAX_WAIT)
        self.assertEqual(Retrying(wait_exponential_multiplier=0.25).wait(3, 0), 2)

    def test_longest_wait_applies_with_jitter(self):
        target = Mock(side_effect=[None, "ready"])
        policy = Retrying(wait_fixed=10, wait_random_min=30, wait_random_max=30,
                          wait_exponential_multiplier=20, wait_jitter_max=10,
                          stop_max_attempt_number=2, retry_on_result=lambda value: value is None)
        with patch("retrying.random.random", return_value=0.5):
            with patch("retrying.time.sleep") as sleep:
                self.assertEqual(policy.call(target), "ready")
        sleep.assert_called_once_with(0.045)


class OutcomeTests(unittest.TestCase):
    def test_exception_class_tuple_and_helper_filter_independently(self):
        for predicate in (IOError, (IOError,), _retry_if_exception_of_type(IOError)):
            with self.subTest(predicate=predicate):
                disallowed = ValueError("wrong type")
                target = Mock(side_effect=[IOError("retry"), disallowed, "unused"])
                with self.assertRaises(ValueError) as caught:
                    Retrying(retry_on_exception=predicate).call(target)
                self.assertIs(caught.exception, disallowed)
                self.assertEqual(target.call_count, 2)

    def test_custom_exception_predicate_sees_the_raised_instance(self):
        failure = ValueError("retry")
        predicate = Mock(return_value=True)
        policy = Retrying(stop_max_attempt_number=2, retry_on_exception=predicate)
        self.assertTrue(policy.call(Mock(side_effect=[failure, True])))
        predicate.assert_called_once_with(failure)

    def test_wrapping_retains_exception_identity_and_traceback(self):
        failure = IOError("retry")

        def fail():
            raise failure

        policy = Retrying(stop_max_attempt_number=1, wrap_exception=True)
        with self.assertRaises(RetryError) as caught:
            policy.call(fail)
        error = caught.exception
        self.assertIs(error.__cause__, failure)
        self.assertEqual(error.last_attempt.attempt_number, 1)
        self.assertTrue(error.last_attempt.has_exception)
        self.assertIs(error.last_attempt.value[1], failure)
        self.assertIn("fail", [frame.name for frame in traceback.extract_tb(error.last_attempt.value[2])])
        with self.assertRaises(IOError) as reraised:
            error.last_attempt.get()
        self.assertIs(reraised.exception, failure)

    def test_nonretryable_exception_can_be_wrapped(self):
        target = Mock(side_effect=ValueError("wrong type"))
        with self.assertRaises(RetryError) as caught:
            Retrying(retry_on_exception=(IOError,), wrap_exception=True).call(target)
        self.assertEqual(caught.exception.last_attempt.attempt_number, 1)
        target.assert_called_once_with()

    def test_rejected_result_exhaustion(self):
        policy = Retrying(stop_max_attempt_number=2, retry_on_result=Retrying.always_reject)
        with self.assertRaises(RetryError) as caught:
            policy.call(lambda: "pending")
        self.assertEqual(caught.exception.last_attempt.get(), "pending")
        self.assertEqual(str(caught.exception), "RetryError[Attempts: 2, Value: pending]")
        self.assertEqual(Retrying(retry_on_result=Retrying.never_reject).call(lambda: "ok"), "ok")

    def test_attempt_can_wrap_manual_exception_record(self):
        failure = ValueError("test")
        attempt = Attempt(("ValueError", failure, None), 1, True)
        self.assertEqual(repr(attempt), "Attempts: 1, Error:\n")
        with self.assertRaises(ValueError) as original:
            attempt.get()
        self.assertIs(original.exception, failure)
        with self.assertRaises(RetryError) as wrapped:
            attempt.get(wrap_exception=True)
        self.assertIs(wrapped.exception.last_attempt, attempt)

    def test_process_control_exceptions_propagate(self):
        target = Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            Retrying(stop_max_attempt_number=3, wrap_exception=True).call(target)
        target.assert_called_once_with()


class CallbackAndConfigurationTests(unittest.TestCase):
    def test_callbacks_receive_attempt_number_in_call_order(self):
        events = Mock()
        policy = Retrying(stop_max_attempt_number=3,
                          before_attempts=events.before, after_attempts=events.after)
        events.target.side_effect = [IOError("transient"), 5]
        self.assertEqual(policy.call(events.target, "input"), 5)
        self.assertEqual(events.mock_calls, [
            call.before(1), call.target("input"), call.after(1),
            call.before(2), call.target("input"), call.after(2),
        ])

    def test_callback_errors_propagate(self):
        hook = Mock(side_effect=RuntimeError("hook failed"))
        with self.assertRaisesRegex(RuntimeError, "hook failed"):
            Retrying(after_attempts=hook).call(lambda: None)
        hook.assert_called_once_with(1)

    def test_equivalent_active_settings(self):
        named = Retrying(stop="stop_after_attempt", wait="fixed_sleep",
                         stop_max_delay=200, retry_on_exception=IOError)
        combined = Retrying(stop_max_attempt_number=5, wait_fixed=1000,
                            retry_on_exception=_retry_if_exception_of_type((IOError,)))
        self.assertEqual(named, combined)
        self.assertEqual(Retrying(wait="no_sleep", wait_fixed=1000), Retrying())
        stop = Mock()
        self.assertEqual(Retrying(stop_func=stop), Retrying(stop_max_delay=400, stop_func=stop))
        self.assertNotEqual(Retrying(stop_func=stop), Retrying(stop_func=Mock()))

    def test_distinct_settings(self):
        self.assertNotEqual(Retrying(stop_max_attempt_number=2), Retrying(stop_max_attempt_number=3))
        self.assertNotEqual(Retrying(wait_fixed=10), Retrying(wait_random_max=10))
        self.assertNotEqual(Retrying(), Retrying(wrap_exception=True))
        self.assertNotEqual(Retrying(), Retrying(wait_jitter_max=10))
        self.assertNotEqual(Retrying(), object())


if __name__ == "__main__":
    unittest.main()
