import unittest
from unittest.mock import patch

from retrying import Attempt, RetryError, Retrying, _retry_if_exception_of_type, retry


class FakeClock:
    def __init__(self):
        self.now_ns = 0
        self.sleeps = []

    def monotonic_ns(self):
        return self.now_ns

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now_ns += round(seconds * 1_000_000_000)


class RetryingTests(unittest.TestCase):
    def test_decorator_forms_preserve_method_metadata_and_reset_attempts(self):
        attempts = []

        class Query:
            @retry
            @retry()
            @retry("stop_after_attempt", "no_sleep", 3, before_attempts=attempts.append)
            def fetch(self, key, *, fn):
                """Return the requested key and suffix."""
                if attempts[-1] == 1:
                    raise IOError("transient")
                return key + fn

        query = Query()
        self.assertEqual(query.fetch("a", fn="!"), "a!")
        self.assertEqual(query.fetch("b", fn="?"), "b?")
        self.assertEqual(attempts, [1, 2, 1, 2])
        self.assertEqual(Query.fetch.__name__, "fetch")
        self.assertEqual(Query.fetch.__doc__, "Return the requested key and suffix.")

    def test_fixed_wait_and_hooks_through_stacked_decorators(self):
        events = []

        @retry(stop_max_attempt_number=1)
        @retry(
            stop_max_attempt_number=3,
            wait_fixed=1000,
            before_attempts=lambda n: events.append(("before", n)),
            after_attempts=lambda n: events.append(("after", n)),
        )
        def unavailable():
            events.append("call")
            raise OSError("offline")

        clock = FakeClock()
        with patch("retrying.time.monotonic_ns", clock.monotonic_ns), patch("retrying.time.sleep", clock.sleep):
            with self.assertRaises(OSError):
                unavailable()

        self.assertEqual(clock.sleeps, [1.0, 1.0])
        self.assertEqual(events, [
            ("before", 1), "call", ("after", 1),
            ("before", 2), "call", ("after", 2),
            ("before", 3), "call", ("after", 3),
        ])

    def test_first_success_accepts_none_and_skips_after_hook(self):
        before, after = [], []
        policy = Retrying(before_attempts=before.append, after_attempts=after.append)
        self.assertIsNone(policy.call(fn=lambda: None))
        self.assertEqual(before, [1])
        self.assertEqual(after, [])

    def test_elapsed_threshold_is_terminal_after_a_rejected_attempt(self):
        clock = FakeClock()
        calls = []

        def unavailable():
            calls.append(clock.now_ns)
            raise IOError("offline")

        policy = Retrying(stop_max_attempt_number=5, stop_max_delay=250, wait_fixed=125)
        with patch("retrying.time.monotonic_ns", clock.monotonic_ns), patch("retrying.time.sleep", clock.sleep):
            with self.assertRaises(IOError):
                policy.call(unavailable)
        self.assertEqual(calls, [0, 125_000_000, 250_000_000])
        self.assertEqual(clock.sleeps, [0.125, 0.125])

    def test_elapsed_limit_distinguishes_just_below_from_exact(self):
        policy = Retrying(stop_max_delay=100)
        for elapsed_ns, should_retry in [(99_999_600, True), (100_000_000, False)]:
            with self.subTest(elapsed_ns=elapsed_ns):
                clock = FakeClock()
                clock.now_ns = 5_000_000_000
                attempts = []

                def recover():
                    attempts.append(clock.now_ns)
                    if len(attempts) == 1:
                        clock.now_ns += elapsed_ns
                        raise IOError("temporary failure")
                    return "ready"

                with patch("retrying.time.monotonic_ns", clock.monotonic_ns):
                    if should_retry:
                        self.assertEqual(policy.call(recover), "ready")
                        self.assertEqual(len(attempts), 2)
                    else:
                        with self.assertRaisesRegex(IOError, "temporary failure"):
                            policy.call(recover)
                        self.assertEqual(len(attempts), 1)

    def test_stop_and_wait_priority_and_named_defaults(self):
        policy = Retrying(stop="stop_after_attempt", wait="fixed_sleep")
        self.assertFalse(policy.stop(4, 1000))
        self.assertTrue(policy.stop(5, 0))
        self.assertEqual(policy.wait(1, 0), 1000)
        self.assertTrue(Retrying(stop="stop_after_delay").stop(1, 100))
        self.assertFalse(Retrying().stop(100, 1000))

        stop = lambda n, ms: ms == 5
        wait = lambda n, ms: n + ms
        policy = Retrying(
            stop="stop_after_attempt", wait="fixed_sleep", stop_max_attempt_number=1,
            wait_fixed=500, stop_func=stop, wait_func=wait,
        )
        self.assertIs(policy.stop, stop)
        self.assertIs(policy.wait, wait)

    def test_wait_composition_and_caps(self):
        policy = Retrying(
            wait_fixed=10, wait_random_min=5, wait_random_max=35,
            wait_incrementing_start=8, wait_incrementing_increment=13,
            wait_incrementing_max=25, wait_exponential_multiplier=7,
            wait_exponential_max=30,
        )
        self.assertEqual(policy.incrementing_sleep(1, 0), 8)
        self.assertEqual(policy.incrementing_sleep(3, 0), 25)
        self.assertEqual(policy.exponential_sleep(1, 0), 14)
        self.assertEqual(policy.exponential_sleep(3, 0), 30)
        with patch("retrying.random.randint", side_effect=[5, 35, 5]) as randint:
            self.assertEqual([policy.wait(n, 0) for n in (1, 2, 3)], [14, 35, 30])
            randint.assert_called_with(5, 35)
        self.assertEqual(Retrying(wait_incrementing_max=20).wait(5, 0), 0)

    def test_jitter_only_between_attempts(self):
        clock = FakeClock()
        policy = Retrying(
            stop_max_attempt_number=3, wait_fixed=1000, wait_jitter_max=200,
            retry_on_result=Retrying.always_reject,
        )
        with patch("retrying.time.monotonic_ns", clock.monotonic_ns), patch("retrying.time.sleep", clock.sleep):
            with patch("retrying.random.random", side_effect=[0.0, 0.5]) as random_draw:
                with self.assertRaises(RetryError) as raised:
                    policy.call(lambda: "retry me")
        self.assertEqual(clock.sleeps, [1.0, 1.1])
        self.assertEqual(random_draw.call_count, 2)
        self.assertEqual(raised.exception.last_attempt.attempt_number, 3)
        self.assertEqual(raised.exception.last_attempt.get(), "retry me")

    def test_exception_filter_and_original_exception(self):
        original = ValueError("bad input")
        calls = []
        rejected = []

        def fail():
            calls.append(1)
            raise original

        def filter_exception(exception):
            rejected.append(exception)
            return isinstance(exception, IOError)

        for predicate in [(IOError,), _retry_if_exception_of_type(IOError), filter_exception]:
            with self.subTest(predicate=predicate):
                calls.clear()
                policy = Retrying(stop_max_attempt_number=3, retry_on_exception=predicate)
                with self.assertRaises(ValueError) as raised:
                    policy.call(fail)
                self.assertIs(raised.exception, original)
                self.assertEqual(len(calls), 1)
        self.assertEqual(rejected, [original])

    def test_wrapped_attempt_preserves_original_traceback(self):
        original = IOError("offline")

        def fail():
            raise original

        policy = Retrying(stop_max_attempt_number=1, wrap_exception=True)
        with self.assertRaises(RetryError) as raised:
            policy.call(fail)
        failure = raised.exception
        attempt = failure.last_attempt
        self.assertIsInstance(attempt, Attempt)
        self.assertIs(attempt.value[1], original)
        self.assertIsNotNone(attempt.value[2])
        self.assertIs(failure.__cause__, original)
        self.assertIn("RetryError[Attempts: 1, Error:", str(failure))
        with self.assertRaises(IOError) as unwrapped:
            attempt.get()
        self.assertIs(unwrapped.exception, original)

    def test_named_and_automatic_configurations_compare_by_active_settings(self):
        named = Retrying(stop="stop_after_attempt", wait="random_sleep", stop_max_delay=10)
        automatic = Retrying(
            stop_max_attempt_number=5, wait_random_min=0, wait_random_max=1000,
            wait_incrementing_max=15, wait_fixed=0,
        )
        self.assertEqual(named, automatic)
        self.assertTrue(named.equivalent_to(automatic))
        self.assertEqual(Retrying(wait="no_sleep"), Retrying(wait_incrementing_max=3))
        self.assertNotEqual(automatic, Retrying(stop_max_attempt_number=5))
        self.assertNotEqual(automatic, object())

    def test_zero_exponential_multiplier_compares_as_no_sleep(self):
        named = Retrying(
            wait="exponential_sleep", wait_exponential_multiplier=0, wait_exponential_max=100,
        )
        automatic = Retrying(wait_exponential_multiplier=0, wait_exponential_max=200)
        self.assertTrue(named.equivalent_to(automatic))
        self.assertEqual(named, Retrying(wait="no_sleep"))

    def test_configurations_include_jitter_filters_hooks_and_wrapping(self):
        hook = lambda attempt: None
        first = Retrying(retry_on_exception=(ValueError, IOError), before_attempts=hook)
        second = Retrying(
            retry_on_exception=_retry_if_exception_of_type((IOError, ValueError)),
            before_attempts=hook,
        )
        self.assertEqual(first, second)
        for settings in [
            {"wait_jitter_max": 10},
            {"wrap_exception": True},
            {"after_attempts": hook},
            {"before_attempts": lambda attempt: None},
            {"retry_on_result": Retrying.always_reject},
            {"retry_on_exception": (ValueError,)},
        ]:
            with self.subTest(settings=settings):
                config = {"retry_on_exception": (ValueError, IOError), "before_attempts": hook}
                config.update(settings)
                self.assertNotEqual(first, Retrying(**config))

    def test_custom_strategies_use_callable_identity(self):
        class Custom:
            def __call__(self, attempts, delay):
                return 0

            def __eq__(self, other):
                return True

        callback = Custom()
        first = Retrying(stop_func=callback, wait_func=callback)
        self.assertEqual(first, Retrying(stop_func=callback, wait_func=callback, wait_fixed=500))
        self.assertNotEqual(first, Retrying(stop_func=callback, wait_func=Custom()))
        self.assertNotEqual(first, Retrying(stop_func=Custom(), wait_func=callback))


if __name__ == "__main__":
    unittest.main()
