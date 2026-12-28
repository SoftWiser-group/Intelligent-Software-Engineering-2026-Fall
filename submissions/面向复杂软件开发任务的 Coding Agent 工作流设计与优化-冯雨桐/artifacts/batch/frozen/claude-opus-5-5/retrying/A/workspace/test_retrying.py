import time
import unittest

from retrying import (MAX_WAIT, Attempt, RetryError, Retrying,
                      _retry_if_exception_of_type, retry)


class TestStopConditions(unittest.TestCase):

    def test_never_stop(self):
        r = Retrying()
        self.assertFalse(r.stop(3, 6546))

    def test_stop_after_attempt(self):
        r = Retrying(stop_max_attempt_number=3)
        self.assertFalse(r.stop(2, 6546))
        self.assertTrue(r.stop(3, 6546))
        self.assertTrue(r.stop(4, 6546))

    def test_stop_after_delay(self):
        r = Retrying(stop_max_delay=1000)
        self.assertFalse(r.stop(2, 999))
        self.assertTrue(r.stop(2, 1000))
        self.assertTrue(r.stop(2, 1001))

    def test_legacy_explicit_stop_type(self):
        Retrying(stop="stop_after_attempt")

    def test_stop_func(self):
        r = Retrying(stop_func=lambda attempt, delay: attempt == delay)
        self.assertFalse(r.stop(1, 3))
        self.assertTrue(r.stop(100, 100))


class TestWaitConditions(unittest.TestCase):

    def test_no_sleep(self):
        r = Retrying()
        self.assertEqual(0, r.wait(18, 9879))

    def test_fixed_sleep(self):
        r = Retrying(wait_fixed=1000)
        self.assertEqual(1000, r.wait(12, 6546))

    def test_incrementing_sleep(self):
        r = Retrying(wait_incrementing_start=500, wait_incrementing_increment=100)
        self.assertEqual(500, r.wait(1, 6546))
        self.assertEqual(600, r.wait(2, 6546))
        self.assertEqual(700, r.wait(3, 6546))

    def test_incrementing_sleep_max(self):
        r = Retrying(wait_incrementing_start=500, wait_incrementing_increment=100,
                     wait_incrementing_max=650)
        self.assertEqual(500, r.wait(1, 0))
        self.assertEqual(600, r.wait(2, 0))
        self.assertEqual(650, r.wait(3, 0))

    def test_random_sleep(self):
        r = Retrying(wait_random_min=1000, wait_random_max=2000)
        times = set(r.wait(1, 6546) for _ in range(1000))
        self.assertTrue(len(times) > 1)
        for t in times:
            self.assertTrue(1000 <= t <= 2000)

    def test_random_sleep_without_min(self):
        r = Retrying(wait_random_max=2000)
        for _ in range(1000):
            self.assertTrue(0 <= r.wait(1, 6546) <= 2000)

    def test_exponential(self):
        r = Retrying(wait_exponential_max=100000)
        self.assertEqual(r.wait(1, 0), 2)
        self.assertEqual(r.wait(2, 0), 4)
        self.assertEqual(r.wait(3, 0), 8)
        self.assertEqual(r.wait(8, 0), 256)

    def test_exponential_with_max_wait(self):
        r = Retrying(wait_exponential_max=40)
        self.assertEqual(r.wait(5, 0), 32)
        self.assertEqual(r.wait(6, 0), 40)
        self.assertEqual(r.wait(50, 0), 40)

    def test_exponential_with_multiplier(self):
        r = Retrying(wait_exponential_multiplier=1000, wait_exponential_max=50000)
        self.assertEqual(r.wait(1, 0), 2000)
        self.assertEqual(r.wait(5, 0), 32000)
        self.assertEqual(r.wait(6, 0), 50000)

    def test_exponential_default_max(self):
        r = Retrying(wait_exponential_multiplier=1)
        self.assertEqual(r.wait(100, 0), MAX_WAIT)

    def test_legacy_explicit_wait_type(self):
        Retrying(wait="exponential_sleep")

    def test_wait_func(self):
        r = Retrying(wait_func=lambda attempt, delay: attempt * delay)
        self.assertEqual(r.wait(1, 5), 5)
        self.assertEqual(r.wait(2, 11), 22)


class CountedFailure(object):
    """Fail with the given exception (or return None) until count is reached."""

    def __init__(self, count, exc=None):
        self.counter = 0
        self.count = count
        self.exc = exc

    def go(self):
        if self.counter < self.count:
            self.counter += 1
            if self.exc is None:
                return None
            raise self.exc("Hi there, I'm a %s" % self.exc.__name__)
        return True


def retry_if_result_none(result):
    return result is None


class TestDecoratorAndCall(unittest.TestCase):

    def test_simple_decorator(self):
        calls = []

        @retry
        def f():
            calls.append(1)
            if len(calls) < 3:
                raise IOError("boom")
            return "ok"

        self.assertEqual(f(), "ok")
        self.assertEqual(len(calls), 3)
        self.assertEqual(f.__name__, "f")

    def test_empty_parens_decorator(self):
        @retry()
        def f():
            return "ok"
        self.assertEqual(f(), "ok")

    def test_stop_max_attempt_with_wait_fixed(self):
        t = CountedFailure(10, IOError)

        @retry(stop_max_attempt_number=3, wait_fixed=10)
        def f():
            return t.go()

        start = time.time()
        self.assertRaises(IOError, f)
        self.assertEqual(t.counter, 3)
        self.assertTrue(time.time() - start >= 0.02)

    def test_retry_on_result(self):
        t = CountedFailure(3)

        @retry(retry_on_result=retry_if_result_none)
        def f():
            return t.go()

        self.assertTrue(f())
        self.assertEqual(t.counter, 3)

    def test_retry_on_result_gives_up(self):
        t = CountedFailure(10)

        @retry(retry_on_result=retry_if_result_none, stop_max_attempt_number=3)
        def f():
            return t.go()

        with self.assertRaises(RetryError) as ctx:
            f()
        self.assertEqual(ctx.exception.last_attempt.attempt_number, 3)
        self.assertFalse(ctx.exception.last_attempt.has_exception)
        self.assertIsNone(ctx.exception.last_attempt.value)

    def test_retry_on_specific_exception(self):
        t = CountedFailure(3, IOError)

        @retry(retry_on_exception=_retry_if_exception_of_type(IOError))
        def f():
            return t.go()

        self.assertTrue(f())

    def test_non_matching_exception_not_retried(self):
        t = CountedFailure(3, ValueError)

        @retry(retry_on_exception=_retry_if_exception_of_type(IOError))
        def f():
            return t.go()

        self.assertRaises(ValueError, f)
        self.assertEqual(t.counter, 1)

    def test_retry_on_exception_tuple(self):
        t = CountedFailure(3, ValueError)

        @retry(retry_on_exception=(IOError, ValueError))
        def f():
            return t.go()

        self.assertTrue(f())

    def test_wrap_exception_non_matching(self):
        t = CountedFailure(3, ValueError)

        @retry(retry_on_exception=_retry_if_exception_of_type(IOError),
               wrap_exception=True)
        def f():
            return t.go()

        with self.assertRaises(RetryError) as ctx:
            f()
        attempt = ctx.exception.last_attempt
        self.assertTrue(attempt.has_exception)
        self.assertIsInstance(attempt.value[1], ValueError)
        self.assertEqual(attempt.attempt_number, 1)
        self.assertIn("Attempts: 1, Error", str(ctx.exception))

    def test_wrap_exception_gives_up(self):
        t = CountedFailure(10, ValueError)

        @retry(retry_on_exception=_retry_if_exception_of_type(ValueError),
               wrap_exception=True, stop_max_attempt_number=3)
        def f():
            return t.go()

        with self.assertRaises(RetryError) as ctx:
            f()
        self.assertEqual(ctx.exception.last_attempt.attempt_number, 3)
        self.assertIsInstance(ctx.exception.last_attempt.value[1], ValueError)

    def test_unwrapped_exception_keeps_original(self):
        t = CountedFailure(10, IOError)

        @retry(stop_max_attempt_number=2)
        def f():
            return t.go()

        with self.assertRaises(IOError) as ctx:
            f()
        self.assertIn("Hi there", str(ctx.exception))
        self.assertEqual(t.counter, 2)

    def test_stop_max_delay(self):
        @retry(stop_max_delay=50, wait_fixed=10)
        def f():
            raise IOError("boom")

        start = time.time()
        self.assertRaises(IOError, f)
        self.assertTrue(time.time() - start < 1.0)

    def test_retrying_call(self):
        t = CountedFailure(2, IOError)
        r = Retrying(stop_max_attempt_number=5, wait_exponential_multiplier=1,
                     wait_exponential_max=10,
                     retry_on_exception=_retry_if_exception_of_type(IOError))
        self.assertTrue(r.call(t.go))
        self.assertEqual(t.counter, 2)

    def test_call_passes_arguments(self):
        r = Retrying()
        self.assertEqual(r.call(lambda a, b=0: a + b, 1, b=2), 3)

    def test_callbacks(self):
        before, after = [], []
        t = CountedFailure(10, IOError)

        @retry(stop_max_attempt_number=3, before_attempts=before.append,
               after_attempts=after.append)
        def f():
            return t.go()

        self.assertRaises(IOError, f)
        self.assertEqual(before, [1, 2, 3])
        self.assertEqual(after, [1, 2, 3])

    def test_callbacks_on_success(self):
        before, after = [], []
        t = CountedFailure(1, IOError)

        @retry(before_attempts=before.append, after_attempts=after.append)
        def f():
            return t.go()

        self.assertTrue(f())
        self.assertEqual(before, [1, 2])
        self.assertEqual(after, [1])

    def test_jitter(self):
        r = Retrying(wait_fixed=0, wait_jitter_max=20, stop_max_attempt_number=3)
        t = CountedFailure(10, IOError)
        start = time.time()
        self.assertRaises(IOError, r.call, t.go)
        self.assertTrue(time.time() - start < 1.0)

    def test_preset_reject_functions(self):
        self.assertTrue(Retrying.always_reject(None))
        self.assertFalse(Retrying.never_reject(None))


class TestAttemptAndError(unittest.TestCase):

    def _exc_info(self, exc):
        import sys
        try:
            raise exc
        except Exception:
            return sys.exc_info()

    def test_attempt_value(self):
        a = Attempt("success", 1, False)
        self.assertEqual(a.get(), "success")
        self.assertEqual(repr(a), "Attempts: 1, Value: success")

    def test_attempt_exception(self):
        a = Attempt(self._exc_info(ValueError("test")), 1, True)
        self.assertRaises(ValueError, a.get)

    def test_attempt_wrap_exception(self):
        a = Attempt(self._exc_info(ValueError("test")), 1, True)
        with self.assertRaises(RetryError) as ctx:
            a.get(wrap_exception=True)
        self.assertIs(ctx.exception.last_attempt, a)

    def test_retry_error_str(self):
        a = Attempt(self._exc_info(ValueError("test")), 3, True)
        self.assertTrue(str(RetryError(a)).startswith("RetryError[Attempts: 3, Error:"))

    def test_should_reject(self):
        r = Retrying(retry_on_result=retry_if_result_none)
        self.assertTrue(r.should_reject(Attempt(None, 1, False)))
        self.assertFalse(r.should_reject(Attempt(1, 1, False)))
        self.assertTrue(r.should_reject(
            Attempt(self._exc_info(IOError("x")), 1, True)))

    def test_version(self):
        import retrying
        self.assertTrue(retrying.__version__)


if __name__ == "__main__":
    unittest.main()
