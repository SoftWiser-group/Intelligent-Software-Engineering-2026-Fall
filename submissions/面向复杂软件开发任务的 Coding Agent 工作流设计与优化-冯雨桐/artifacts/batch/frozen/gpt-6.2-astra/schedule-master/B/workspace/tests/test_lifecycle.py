import datetime as dt
import unittest
from unittest.mock import Mock

import schedule
from test_next_run import clock


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.start = dt.datetime(2025, 1, 6, 10)
        self.scheduler = schedule.Scheduler()

    def test_late_poll_orders_jobs_and_skips_missed_runs(self):
        calls = []
        with clock(self.start):
            for minutes, name in [(30, 'third'), (1, 'first'), (1, 'second'), (90, 'future')]:
                self.scheduler.every(minutes).minutes.do(calls.append, name)
        with clock(self.start + dt.timedelta(hours=1)):
            self.scheduler.run_pending()
            self.scheduler.run_pending()
        self.assertEqual(calls, ['first', 'second', 'third'])

    def test_default_scheduler_status(self):
        self.addCleanup(schedule.clear)
        with clock(self.start):
            job = schedule.every().hour.do(int).tag('hourly')
            self.assertIsNone(job.last_run)
            self.assertFalse(job.should_run)
            self.assertEqual(schedule.idle_seconds(), 3600)
            self.assertEqual(schedule.next_run('hourly'), job.next_run)
            self.assertIsNone(schedule.next_run('absent'))
        due = self.start + dt.timedelta(hours=1)
        with clock(due):
            self.assertTrue(job.should_run)
            schedule.run_pending()
            self.assertEqual(job.last_run, due)
            self.assertEqual(schedule.next_run(), due + dt.timedelta(hours=1))
            schedule.clear()
            self.assertIsNone(schedule.idle_seconds())
            self.assertIsNone(schedule.default_scheduler.next_run)

    def test_repeat_binds_arguments_and_preserves_function(self):
        calls = []

        @schedule.repeat(self.scheduler.every().day, 42, label='registered')
        @schedule.repeat(self.scheduler.every().hour)
        def record(number=0, label='default'):
            calls.append((number, label))

        record(1)
        self.scheduler.run_all()
        self.assertEqual(calls, [(1, 'default'), (0, 'default'), (42, 'registered')])

    def test_callback_failure_preserves_due_time(self):
        with clock(self.start):
            callback = Mock(side_effect=RuntimeError('callback failed'))
            job = self.scheduler.every().minute.do(callback)
        due = job.next_run
        with clock(due), self.assertRaisesRegex(RuntimeError, 'callback failed'):
            self.scheduler.run_pending()
        self.assertIsNone(job.last_run)
        self.assertEqual(job.next_run, due)

    def test_manage_overlapping_tags(self):
        self.addCleanup(schedule.clear)
        registry = schedule.jobs
        a = schedule.every().minute.do(int).tag('shared', 'shared', 'a')
        b = schedule.every().day.do(int).tag('shared', 'b')
        with self.assertRaises(TypeError):
            a.tag('extra', [])
        self.assertEqual(a.tags, {'a', 'shared'})
        self.assertEqual(schedule.get_jobs('shared'), [a, b])
        schedule.get_jobs().clear()
        schedule.clear('b')
        self.assertEqual(registry, [a])
        schedule.cancel_job(b)
        schedule.cancel_job(a)
        self.assertEqual(registry, [])

    def test_self_cancellation_during_run_all(self):
        for marker in (schedule.CancelJob, schedule.CancelJob()):
            self.scheduler.every().hour.do(Mock(return_value=marker))
        remaining = self.scheduler.every().day.do(int)
        self.scheduler.run_all()
        self.assertEqual(self.scheduler.jobs, [remaining])
        self.assertIsNotNone(remaining.last_run)

    def test_deadline_forms(self):
        expected = self.start + dt.timedelta(hours=2, seconds=5)
        with clock(self.start):
            for value in [expected, expected.time(), expected - self.start,
                          '12:00:05', '2025-01-06 12:00:05']:
                self.assertEqual(self.scheduler.every().day.until(value).cancel_after, expected)
            for value in ['12:00', '2025-01-06 12:00']:
                self.assertEqual(self.scheduler.every().day.until(value).cancel_after,
                                 expected.replace(second=0))
            for invalid in ['yesterday', '09:59', dt.timedelta(seconds=-1)]:
                with self.assertRaises(schedule.ScheduleValueError):
                    self.scheduler.every().minute.until(invalid)
            with self.assertRaises(TypeError):
                self.scheduler.every().minute.until(42)

    def test_deadline_is_inclusive(self):
        for seconds, expected_calls in [(5, 1), (6, 0)]:
            callback = Mock()
            with clock(self.start):
                self.scheduler.every(5).seconds.until(dt.timedelta(seconds=5)).do(callback)
            with clock(self.start + dt.timedelta(seconds=seconds)):
                self.scheduler.run_pending()
            self.assertEqual(callback.call_count, expected_calls)
            self.assertEqual(self.scheduler.jobs, [])
