import datetime
import unittest
from unittest.mock import Mock, call, patch

import schedule
from schedule import IntervalError, every, repeat


class CoreSchedulerTests(unittest.TestCase):
    def setUp(self):
        schedule.clear()
        self.addCleanup(schedule.clear)
        self.scheduler = schedule.Scheduler()
        self.start = datetime.datetime(2020, 1, 1, 9)
        clock_patch = patch.object(schedule.datetime, "datetime", wraps=datetime.datetime)
        self.clock = clock_patch.start()
        self.addCleanup(clock_patch.stop)
        self.clock.now.return_value = self.start

    def advance(self, **elapsed):
        self.clock.now.return_value += datetime.timedelta(**elapsed)
        return self.clock.now.return_value

    def test_build_jobs_and_register_only_on_do(self):
        for unit in ("second", "minute", "hour", "day", "week"):
            with self.subTest(unit=unit):
                job = self.scheduler.every()
                plural = unit + "s"
                self.assertEqual(job.interval, 1)
                self.assertIs(getattr(job, unit), job)
                self.assertIs(getattr(job, plural), job)
                self.assertEqual(job.unit, plural)
                self.assertNotIn(job, self.scheduler.jobs)
                self.assertIs(job.do(Mock()), job)
                self.assertEqual(
                    job.next_run, self.start + datetime.timedelta(**{plural: 1})
                )
                with self.assertRaises(IntervalError):
                    getattr(self.scheduler.every(2), unit)
        self.assertEqual(len(self.scheduler.jobs), 5)

    def test_pending_runs_due_jobs_in_order_and_skips_missed_runs(self):
        executed = Mock()
        self.scheduler.every().day.do(executed, "day")
        self.scheduler.every().hour.do(executed, "hour")
        self.scheduler.every().minute.do(executed, "minute")

        self.scheduler.run_pending()
        executed.assert_not_called()
        self.advance(days=1)
        self.scheduler.run_pending()
        self.scheduler.run_pending()
        self.assertEqual(executed.call_args_list, [call("minute"), call("hour"), call("day")])

    def test_run_all_uses_snapshot_and_delay(self):
        executed = Mock()
        late_job = Mock()

        def register_job():
            executed("first")
            self.scheduler.every().minute.do(late_job)
            return schedule.CancelJob

        self.scheduler.every().minute.do(register_job)
        self.scheduler.every().day.do(executed, "second")
        with patch.object(schedule.time, "sleep") as sleep:
            self.scheduler.run_all(delay_seconds=2)
        self.assertEqual(executed.call_args_list, [call("first"), call("second")])
        self.assertEqual(sleep.call_args_list, [call(2), call(2)])
        late_job.assert_not_called()
        self.assertEqual(len(self.scheduler.jobs), 2)

    def test_repeat_preserves_callable_and_binds_arguments(self):
        executed = Mock()

        def job(value, flag, default=None):
            executed(value, flag, default)

        self.assertIs(repeat(every().minute, 3, flag=True)(job), job)

        @repeat(every().hour)
        def another_job():
            executed("decorated")

        schedule.run_all()
        self.assertEqual(executed.call_args_list, [call(3, True, None), call("decorated")])

    def test_failed_callback_propagates_and_preserves_run_status(self):
        error = RuntimeError("task failed")
        job = self.scheduler.every().minute.do(Mock(side_effect=error))
        scheduled_time = job.next_run
        self.advance(minutes=1)
        with self.assertRaises(RuntimeError) as raised:
            self.scheduler.run_pending()
        self.assertIs(raised.exception, error)
        self.assertIsNone(job.last_run)
        self.assertEqual(job.next_run, scheduled_time)
        self.assertIn(job, self.scheduler.jobs)

    def test_tags_clearing_and_cancellation(self):
        first = every().hour.do(Mock()).tag("group", "group", 0)
        second = every().day.do(Mock()).tag("group", "daily")
        third = every().minute.do(lambda: schedule.CancelJob())
        self.assertEqual(first.tags, {"group", 0})
        with self.assertRaises(TypeError):
            first.tag("new", [])
        self.assertEqual(first.tags, {"group", 0})
        self.assertEqual(schedule.get_jobs("group"), [first, second])
        snapshot = schedule.get_jobs()
        snapshot.clear()
        self.assertEqual(schedule.jobs, [first, second, third])

        schedule.cancel_job(self.scheduler.every())
        schedule.run_all()
        self.assertNotIn(third, schedule.jobs)
        schedule.clear("daily")
        self.assertEqual(schedule.jobs, [first])
        schedule.cancel_job(first)
        self.assertEqual(schedule.jobs, [])
        every().minute.do(Mock())
        schedule.clear()
        self.assertIs(schedule.jobs, schedule.default_scheduler.jobs)
        self.assertEqual(schedule.jobs, [])

    def test_run_status_and_tagged_next_run(self):
        self.assertIsNone(schedule.next_run())
        self.assertIsNone(schedule.idle_seconds())
        hourly = every().hour.do(Mock()).tag("hourly")
        daily = every().day.do(Mock()).tag("daily")
        self.assertIsNone(hourly.last_run)
        self.assertFalse(hourly.should_run)
        self.assertEqual(schedule.next_run(), hourly.next_run)
        self.assertEqual(schedule.next_run("daily"), daily.next_run)
        self.assertIsNone(schedule.next_run("missing"))
        self.assertEqual(schedule.idle_seconds(), 3600)

        now = self.advance(hours=1, minutes=2)
        self.assertTrue(hourly.should_run)
        self.assertEqual(schedule.idle_seconds(), -120)
        schedule.run_pending()
        self.assertEqual(hourly.last_run, now)
        self.assertEqual(hourly.next_run, now + datetime.timedelta(hours=1))
        self.assertIsNone(daily.last_run)
