import datetime
import os
import time
import unittest
from unittest.mock import Mock, call, patch

import schedule


DateTime = datetime.datetime
UTC = datetime.timezone.utc


class FrozenDateTime(DateTime):
    instant = DateTime(2024, 1, 3, 9, tzinfo=UTC)

    @classmethod
    def now(cls, tz=None):
        if tz is None:
            return cls.instant.astimezone().replace(tzinfo=None)
        return cls.instant.astimezone(tz)


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.scheduler = schedule.Scheduler()
        clock_patch = patch.object(schedule.datetime, "datetime", FrozenDateTime)
        clock_patch.start()
        self.addCleanup(clock_patch.stop)
        self.set_clock(3, 9)

    def set_clock(self, day, hour, minute=0, second=0):
        local = DateTime(2024, 1, day, hour, minute, second)
        FrozenDateTime.instant = local.astimezone(UTC)

    def test_daily_at_time_respects_interval(self):
        calls = []
        daily = self.scheduler.every().day.at("10:30").do(calls.append, "daily")
        alternate = self.scheduler.every(2).days.at("10:30").do(calls.append, "alternate")
        self.assertEqual(daily.next_run, DateTime(2024, 1, 3, 10, 30))
        self.assertEqual(alternate.next_run, DateTime(2024, 1, 5, 10, 30))
        self.set_clock(3, 10, 30)
        self.scheduler.run_pending()
        self.assertEqual(calls, ["daily"])
        self.assertEqual(daily.next_run, DateTime(2024, 1, 4, 10, 30))
        self.set_clock(5, 10, 30)
        self.scheduler.run_pending()
        self.assertEqual(calls, ["daily", "daily", "alternate"])
        self.assertEqual(alternate.next_run, DateTime(2024, 1, 7, 10, 30))

    def test_weekday_rolls_forward_if_time_passed(self):
        today = self.scheduler.every().wednesday.at("14:12").do(Mock())
        following = self.scheduler.every().wednesday.at("08:59").do(Mock())
        thursday = self.scheduler.every().thursday.at("08:59").do(Mock())
        self.assertEqual(today.next_run, DateTime(2024, 1, 3, 14, 12))
        self.assertEqual(following.next_run, DateTime(2024, 1, 10, 8, 59))
        self.assertEqual(thursday.next_run, DateTime(2024, 1, 4, 8, 59))
        self.set_clock(3, 14, 12)
        self.scheduler.run_pending()
        self.assertEqual(today.next_run, DateTime(2024, 1, 10, 14, 12))

    def test_weekday_validation(self):
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
            with self.subTest(day=day):
                with self.assertRaisesRegex(
                    schedule.IntervalError,
                    rf"Scheduling \.{day}\(\) jobs is only allowed for weekly jobs\. "
                    rf"Using \.{day}\(\) on a job scheduled to run every 2 or more "
                    r"weeks is not supported\.",
                ):
                    getattr(self.scheduler.every(2), day)
        job = self.scheduler.every().day
        job.start_day = "monday"
        with self.assertRaises(schedule.ScheduleValueError):
            job.do(Mock())
        job.unit = "weeks"
        job.start_day = "unknown"
        with self.assertRaises(schedule.ScheduleValueError):
            job.do(Mock())
        job.unit = "unknown"
        with self.assertRaises(schedule.ScheduleValueError):
            job.do(Mock())
        self.assertEqual(self.scheduler.jobs, [])

    def test_weekday_rejects_multiweek_ranges_in_both_builder_orders(self):
        message = (
            "Scheduling .wednesday() jobs is only allowed for weekly jobs. "
            "Using .wednesday() on a job scheduled to run every 2 or more "
            "weeks is not supported."
        )
        for build_job in (
            lambda: self.scheduler.every().to(2).wednesday,
            lambda: self.scheduler.every().wednesday.to(2),
        ):
            with self.assertRaises(schedule.IntervalError) as raised:
                build_job().do(Mock())
            self.assertEqual(str(raised.exception), message)
        self.assertEqual(self.scheduler.jobs, [])
        weekly = self.scheduler.every().wednesday.to(1).at("14:12").do(Mock())
        self.assertEqual(weekly.next_run, DateTime(2024, 1, 3, 14, 12))

    def test_wall_time_format_validation(self):
        for time_text in ("25:00", "10:61", "10:30:61", "1:0:0", "1:30", "10:30\n"):
            with self.subTest(time_text=time_text):
                with self.assertRaises(schedule.ScheduleValueError):
                    self.scheduler.every().day.at(time_text)
        with self.assertRaises(TypeError):
            self.scheduler.every().day.at(1030)
        with self.assertRaises(schedule.ScheduleValueError):
            self.scheduler.every().second.at(":30")
        with self.assertRaises(schedule.ScheduleValueError):
            self.scheduler.every().week.at("10:30")

    def test_hour_and_minute_wall_times(self):
        hourly = self.scheduler.every().hour.at(":40").do(Mock())
        hourly_with_seconds = self.scheduler.every().hour.at("10:15").do(Mock())
        minutely = self.scheduler.every().minute.at(":42").do(Mock())
        self.assertEqual(hourly.next_run, DateTime(2024, 1, 3, 9, 40))
        self.assertEqual(hourly_with_seconds.next_run, DateTime(2024, 1, 3, 9, 10, 15))
        self.assertEqual(minutely.next_run, DateTime(2024, 1, 3, 9, 0, 42))

    def test_random_range_selects_both_bounds_and_reschedules(self):
        with self.assertRaises(schedule.ScheduleError):
            self.scheduler.every(6).to(5).minutes.do(Mock())
        callback = Mock()
        with patch.object(schedule.random, "randint", side_effect=[5, 10]) as draw:
            job = self.scheduler.every(5).to(10).minutes.do(callback)
            self.assertEqual(job.next_run, DateTime(2024, 1, 3, 9, 5))
            self.set_clock(3, 9, 5)
            self.scheduler.run_pending()
            self.assertEqual(job.next_run, DateTime(2024, 1, 3, 9, 15))
        self.assertEqual(draw.call_args_list, [call(5, 10), call(5, 10)])
        callback.assert_called_once_with()

    def test_zone_wall_times_fire_at_distinct_instants(self):
        calls = []
        FrozenDateTime.instant = DateTime(2024, 1, 3, 9, tzinfo=UTC)
        utc_job = self.scheduler.every().day.at("10:30", "UTC").do(calls.append, "UTC")
        eastern = self.scheduler.every().day.at("10:30", "America/New_York")
        eastern.do(calls.append, "New York")
        for hour, job in ((10, utc_job), (15, eastern)):
            instant = DateTime(2024, 1, 3, hour, 30, tzinfo=UTC)
            self.assertEqual(job.next_run, instant.astimezone().replace(tzinfo=None))
        FrozenDateTime.instant = DateTime(2024, 1, 3, 10, 30, tzinfo=UTC)
        self.scheduler.run_pending()
        self.assertEqual(calls, ["UTC"])
        FrozenDateTime.instant = DateTime(2024, 1, 3, 15, 30, tzinfo=UTC)
        self.scheduler.run_pending()
        self.assertEqual(calls, ["UTC", "New York"])
        with self.assertRaises(schedule.ScheduleValueError):
            self.scheduler.every().day.at("10:30", "Nowhere/Unknown")

    @unittest.skipUnless(hasattr(time, "tzset"), "requires a configurable local timezone")
    def test_fall_back_keeps_distinct_instants_with_the_same_local_time(self):
        self.addCleanup(time.tzset)
        local_zone = patch.dict(os.environ, {"TZ": "America/New_York"})
        local_zone.start()
        self.addCleanup(local_zone.stop)
        time.tzset()

        FrozenDateTime.instant = DateTime(2024, 11, 3, 5, tzinfo=UTC)
        calls = []
        later = self.scheduler.every().day.at("06:30", "UTC").do(calls.append, "later")
        earlier = self.scheduler.every().day.at("01:30", "America/New_York").do(
            calls.append, "earlier"
        )
        repeated_time = DateTime(2024, 11, 3, 1, 30)
        self.assertEqual(earlier.next_run, repeated_time)
        self.assertEqual(later.next_run, repeated_time)
        self.assertLess(earlier, later)
        self.assertEqual(self.scheduler.idle_seconds, 1800)

        FrozenDateTime.instant = DateTime(2024, 11, 3, 5, 30, tzinfo=UTC)
        self.scheduler.run_pending()
        self.scheduler.run_pending()
        self.assertEqual(calls, ["earlier"])
        self.assertEqual(self.scheduler.idle_seconds, 3600)

        FrozenDateTime.instant = DateTime(2024, 11, 3, 6, 30, tzinfo=UTC)
        self.scheduler.run_pending()
        self.scheduler.run_pending()
        self.assertEqual(calls, ["earlier", "later"])

    def test_dst_gap_shifts_wall_time_forward(self):
        FrozenDateTime.instant = DateTime(2024, 3, 9, 12, tzinfo=UTC)
        job = self.scheduler.every().day.at("02:30", "America/New_York").do(Mock())
        shifted = DateTime(2024, 3, 10, 7, 30, tzinfo=UTC)
        self.assertEqual(job.next_run, shifted.astimezone().replace(tzinfo=None))
        FrozenDateTime.instant = shifted
        self.scheduler.run_pending()
        following = DateTime(2024, 3, 11, 6, 30, tzinfo=UTC)
        self.assertEqual(job.next_run, following.astimezone().replace(tzinfo=None))

    def test_until_parses_forms_and_rejects_invalid_deadlines(self):
        expected = DateTime(2024, 1, 3, 10, 30)
        for value in (
            expected,
            datetime.time(10, 30),
            datetime.timedelta(hours=1, minutes=30),
            "10:30",
            "10:30:00",
            "2024-01-03 10:30",
            "2024-01-03 10:30:00",
        ):
            with self.subTest(value=value):
                self.assertEqual(self.scheduler.every().day.until(value).cancel_after, expected)
        for value in ("invalid", "01-01-3000", "08:59", datetime.timedelta(seconds=-1)):
            with self.subTest(value=value):
                with self.assertRaises(schedule.ScheduleValueError):
                    self.scheduler.every().day.until(value)
        with self.assertRaises(TypeError):
            self.scheduler.every().day.until(123)

    def test_until_allows_exact_deadline_then_cancels(self):
        callback = Mock()
        job = self.scheduler.every(5).seconds.until("09:00:10").do(callback)
        self.set_clock(3, 9, 0, 5)
        self.scheduler.run_pending()
        self.assertIn(job, self.scheduler.jobs)
        self.set_clock(3, 9, 0, 10)
        self.scheduler.run_all()
        self.assertEqual(callback.call_count, 2)
        self.assertEqual(job.last_run, DateTime(2024, 1, 3, 9, 0, 10))
        self.assertNotIn(job, self.scheduler.jobs)

    def test_until_skips_overdue_callback(self):
        callback = Mock()
        job = self.scheduler.every(5).seconds.until("09:00:10").do(callback)
        self.set_clock(3, 9, 0, 11)
        self.scheduler.run_pending()
        callback.assert_not_called()
        self.assertIsNone(job.last_run)
        self.assertNotIn(job, self.scheduler.jobs)
