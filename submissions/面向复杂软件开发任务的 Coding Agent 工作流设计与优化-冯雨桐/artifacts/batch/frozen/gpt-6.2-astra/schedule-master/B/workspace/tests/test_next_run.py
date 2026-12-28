import datetime as dt
import os
import time
import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch

from schedule import IntervalError, ScheduleError, Scheduler, ScheduleValueError


@contextmanager
def clock(instant):
    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(instant.timestamp(), tz)

    with patch('schedule.core.datetime.datetime', Clock):
        yield


class NextRunTests(unittest.TestCase):
    def setUp(self):
        self.scheduler = Scheduler()
        self.every = self.scheduler.every
        self.now = dt.datetime(2010, 1, 6, 10, 29)  # Wednesday

    def test_units_and_registration(self):
        with clock(self.now):
            for unit in ('seconds', 'minutes', 'hours', 'days', 'weeks'):
                builder = getattr(self.every(2), unit)
                self.assertNotIn(builder, self.scheduler.jobs)
                callback = Mock()
                job = builder.do(callback, 123, flag=True)
                self.assertEqual(self.scheduler.jobs.count(job), 1)
                self.assertEqual(job.next_run, self.now + dt.timedelta(**{unit: 2}))
                callback.assert_not_called()
                job.job_func()
                callback.assert_called_once_with(123, flag=True)
                with self.assertRaises(IntervalError):
                    getattr(self.every(2), unit[:-1])
            with self.assertRaises(IntervalError):
                self.every(2).wednesday

    def test_wall_times(self):
        target = self.now.replace(minute=30)
        with clock(self.now):
            self.assertEqual(self.every().day.at('10:30').do(int).next_run, target)
            self.assertEqual(self.every().wednesday.at('10:30').do(int).next_run, target)
            self.assertEqual(self.every(2).days.at('10:30').do(int).next_run,
                             target + dt.timedelta(days=2))
        with clock(target + dt.timedelta(seconds=1)):
            self.assertEqual(self.every().wednesday.at('10:30').do(int).next_run,
                             target + dt.timedelta(weeks=1))

    def test_invalid_times(self):
        for value in ('1:00', '09:1:01', '24:00', '09:61', '10:30:60'):
            with self.subTest(value=value), self.assertRaises(ScheduleValueError):
                self.every().day.at(value)

    def test_range_endpoints(self):
        with clock(self.now), patch('schedule.core.random.randint', side_effect=[5, 10]) as draw:
            job = self.every(5).to(10).minutes.do(int)
            self.assertEqual(job.next_run, self.now + dt.timedelta(minutes=5))
            with clock(job.next_run):
                self.scheduler.run_pending()
            self.assertEqual(job.next_run, self.now + dt.timedelta(minutes=15))
            self.assertEqual(draw.call_count, 2)
            draw.assert_called_with(5, 10)
        with self.assertRaises(ScheduleError):
            self.every(10).to(5).minutes.do(int)
        self.assertEqual(self.scheduler.jobs, [job])

    @unittest.skipUnless(hasattr(time, 'tzset'), 'requires a configurable local timezone')
    def test_utc_deadline_across_new_york_fall_back(self):
        utc = dt.timezone.utc
        first = dt.datetime(2025, 11, 2, 5, 30, tzinfo=utc)
        second = first + dt.timedelta(hours=1)
        runs = []
        try:
            with patch.dict(os.environ, TZ='America/New_York'):
                time.tzset()
                with clock(first - dt.timedelta(hours=1)):
                    job = self.every().day.at('06:30', 'UTC').do(
                        lambda: runs.append(dt.datetime.now(utc))
                    )
                    self.assertEqual(job.next_run, dt.datetime(2025, 11, 2, 1, 30))
                    self.assertEqual(job.next_run.fold, 1)
                with clock(first):
                    self.assertEqual(self.scheduler.idle_seconds, 3600)
                    self.scheduler.run_pending()
                    self.assertEqual(runs, [])
                with clock(second):
                    self.assertEqual(self.scheduler.idle_seconds, 0)
                    self.scheduler.run_pending()
                    self.scheduler.run_pending()
                self.assertEqual(runs, [second])
        finally:
            time.tzset()

    @unittest.skipUnless(hasattr(time, 'tzset'), 'requires a configurable local timezone')
    def test_tokyo_wall_time_from_utc(self):
        try:
            with patch.dict(os.environ, TZ='UTC'):
                time.tzset()
                with clock(dt.datetime(2010, 1, 6, 23, 0)):
                    callback = Mock()
                    job = self.every().day.at('10:30', 'Asia/Tokyo').do(callback)
                    self.assertEqual(job.next_run, dt.datetime(2010, 1, 7, 1, 30))
                with clock(job.next_run):
                    self.scheduler.run_pending()
                    callback.assert_called_once_with()
                    self.assertEqual(job.next_run, dt.datetime(2010, 1, 8, 1, 30))
        finally:
            time.tzset()
