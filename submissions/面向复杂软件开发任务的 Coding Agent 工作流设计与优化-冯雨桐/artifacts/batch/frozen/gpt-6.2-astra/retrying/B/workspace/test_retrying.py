from pathlib import Path
import doctest
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from retrying import Attempt, RetryError, Retrying, retry


class PolicyTests(unittest.TestCase):
    def test_equality_uses_resolved_wait_implementation(self):
        class ShortWait(Retrying):
            def fixed_sleep(self, attempt, delay):
                return 10

        short = ShortWait(wait_fixed=1000)
        base = Retrying(wait_fixed=1000)
        self.assertEqual(short.wait(1, 0), 10)
        self.assertNotEqual(short, base)
        self.assertEqual(short, ShortWait(wait='fixed_sleep'))
        self.assertEqual(base, Retrying(wait='fixed_sleep'))

    def test_subclass_methods_as_named_strategies(self):
        class Policy(Retrying):
            def fast(self, attempt, delay):
                return 2 * attempt

            def twice(self, attempt, delay):
                return attempt >= 2

        policy = Policy(stop='twice', wait='fast', wait_fixed=1000)
        self.assertFalse(policy.stop(1, 0))
        self.assertTrue(policy.stop(2, 0))
        self.assertEqual(policy.wait(1, 0), 2)
        self.assertEqual(policy, Policy(stop='twice', wait='fast'))

    def test_policy_selection_and_limits(self):
        default = Retrying()
        self.assertFalse(default.stop(6, 101))
        self.assertEqual(default.wait(6, 101), 0)
        limits = Retrying(stop_max_attempt_number=3, stop_max_delay=10)
        self.assertFalse(limits.stop(2, 9))
        self.assertTrue(limits.stop(3, 0))
        self.assertTrue(limits.stop(1, 10))
        self.assertTrue(Retrying(stop_max_attempt_number=1).stop(1, 0))

        fixed = Retrying(wait='fixed_sleep', wait_exponential_multiplier=999)
        self.assertEqual(fixed, Retrying(wait_fixed=1000))
        self.assertEqual(fixed.wait(1, 0), 1000)
        custom = Retrying(wait='fixed_sleep', wait_func=min, stop_func=max)
        self.assertEqual(custom, Retrying(wait_func=min, stop_func=max))
        self.assertEqual(custom.wait(4, 3), 3)
        self.assertNotEqual(Retrying(before_attempts=lambda n: n),
                            Retrying(before_attempts=lambda n: n))

        waits = Retrying(wait_fixed=3, wait_random_min=3, wait_random_max=9,
                         wait_incrementing_start=10, wait_incrementing_increment=15,
                         wait_incrementing_max=20, wait_exponential_multiplier=4,
                         wait_exponential_max=30, wait_jitter_max=2)
        with patch('retrying.random.randint', return_value=9) as sample:
            self.assertEqual(waits.wait(1, 0), 10)
            sample.assert_called_once_with(3, 9)
            self.assertEqual(waits.exponential_sleep(1, 0), 8)
            self.assertEqual(waits.wait(2, 0), 20)
            with patch('retrying.random.uniform', return_value=2) as jitter:
                self.assertEqual(waits.wait_with_jitter(3, 0), 32)
                jitter.assert_called_once_with(0, 2)


class AttemptTests(unittest.TestCase):
    def test_outcome_retrieval(self):
        value = object()
        self.assertIs(Attempt(value, 1, False).get(True), value)
        try:
            raise ValueError('invalid')
        except ValueError:
            attempt = Attempt(sys.exc_info(), 2, True)
        try:
            attempt.get()
        except ValueError as error:
            self.assertIs(error, attempt.value[1])
            tb = error.__traceback__
            while tb.tb_next is not None:
                tb = tb.tb_next
            self.assertIs(tb, attempt.value[2])
        else:
            self.fail('expected original ValueError')
        with self.assertRaises(RetryError) as caught:
            attempt.get(True)
        self.assertIs(caught.exception.last_attempt, attempt)
        self.assertIs(caught.exception.__cause__, attempt.value[1])


class ExecutionTests(unittest.TestCase):
    def test_target_keywords_named_fn_and_self(self):
        def target(*, fn, self):
            return fn, self

        self.assertEqual(retry(target)(fn=7, self=8), (7, 8))
        self.assertEqual(Retrying().call(target, fn=7, self=8), (7, 8))

    @patch('retrying.time.sleep')
    def test_default_decorators_forward_arguments(self, sleep):
        for decorator in (retry, retry()):
            target = Mock(side_effect=[IOError(), 'ok'])

            @decorator
            def forward(*args, **kwargs):
                return target(*args, **kwargs)

            self.assertEqual(forward('item', limit=4), 'ok')
            self.assertEqual(target.call_args_list, [call('item', limit=4)] * 2)
            self.assertEqual(forward.__name__, 'forward')
        self.assertEqual(sleep.call_args_list, [call(0)] * 2)

    def test_hooks_bracket_every_attempt_and_wait_only_between(self):
        events = []
        values = iter([None, None, 'ready'])

        @retry(stop_max_attempt_number=3, wait_fixed=1000,
               retry_on_result=lambda value: value is None,
               before_attempts=lambda n: events.append(('before', n)),
               after_attempts=lambda n: events.append(('after', n)))
        def poll():
            events.append('poll')
            return next(values)

        with patch('retrying.time.sleep', side_effect=lambda s: events.append(('sleep', s))):
            self.assertEqual(poll(), 'ready')
        self.assertEqual(events, [('before', 1), 'poll', ('after', 1), ('sleep', 1),
                                  ('before', 2), 'poll', ('after', 2), ('sleep', 1),
                                  ('before', 3), 'poll', ('after', 3)])

    @patch('retrying.time.sleep')
    def test_exception_filter_and_wrapping(self, sleep):
        error = ValueError('bad input')
        target = Mock(side_effect=[IOError(), error])
        policy = Retrying(retry_on_exception=(IOError,), stop_max_attempt_number=4)
        with self.assertRaises(ValueError) as caught:
            policy.call(target, 3, limit=4)
        self.assertIs(caught.exception, error)
        self.assertEqual(target.call_args_list, [call(3, limit=4)] * 2)
        sleep.assert_called_once_with(0)

        for retry_type in (IOError, ValueError):
            wrapped = Retrying(retry_on_exception=retry_type, wrap_exception=True,
                               stop_max_attempt_number=1)
            with self.assertRaises(RetryError) as caught:
                wrapped.call(Mock(side_effect=error))
            self.assertIs(caught.exception.__cause__, error)
            self.assertEqual(caught.exception.last_attempt.attempt_number, 1)
        sleep.assert_called_once()

    @patch('retrying.time.monotonic_ns', side_effect=[0, 0, 15_000_000])
    @patch('retrying.random.uniform', return_value=5)
    @patch('retrying.time.sleep')
    def test_rejected_results_stop_at_elapsed_limit(self, sleep, jitter, clock):
        policy = Retrying(retry_on_result=lambda value: value is None, stop_max_delay=15,
                          wait_exponential_multiplier=8, wait_exponential_max=10,
                          wait_jitter_max=5)
        with self.assertRaises(RetryError) as caught:
            policy.call(lambda: None)
        self.assertEqual(caught.exception.last_attempt.attempt_number, 2)
        self.assertIsNone(caught.exception.last_attempt.get())
        sleep.assert_called_once_with(0.015)
        jitter.assert_called_once_with(0, 5)


class PackagingTests(unittest.TestCase):
    def test_offline_install(self):
        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as destination:
            subprocess.run([sys.executable, '-m', 'pip', '--isolated', 'install',
                            '--quiet', '--no-index', '--no-deps', '--no-build-isolation',
                            '--no-cache-dir', '--target', destination, str(root)], check=True)
            # Load only the new distribution from the temporary working directory.
            subprocess.run([sys.executable, '-ES', '-c', '''
from importlib.metadata import requires, version
from retrying import Attempt, RetryError, Retrying, retry, __version__
assert version('retrying') == __version__
assert 'six>=1.7.0' in [s.replace(' ', '') for s in requires('retrying')]
assert retry()(lambda: 42)() == 42
'''], cwd=destination, check=True)


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocFileSuite('README.rst'))
    return tests
