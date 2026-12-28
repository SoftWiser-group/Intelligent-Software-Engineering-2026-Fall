"""Unit tests for schedule.py (slice 1: job management)."""
import datetime
import unittest
from unittest import mock

import schedule
from schedule import (
    IntervalError,
    ScheduleError,
    ScheduleValueError,
    every,
    repeat,
)


def make_mock_job(name=None):
    job = mock.Mock()
    job.__name__ = name or "job"
    return job


class mock_datetime:
    """Monkey-patch datetime.datetime.now() to return a fixed moment."""

    def __init__(self, year, month, day, hour, minute, second=0):
        self.year = year
        self.month = month
        self.day = day
        self.hour = hour
        self.minute = minute
        self.second = second
        self.original_datetime = None

    def __enter__(self):
        fixed = (self.year, self.month, self.day, self.hour, self.minute, self.second)

        class MockDate(datetime.datetime):
            @classmethod
            def today(cls):
                return cls(*fixed[:3])

            @classmethod
            def now(cls, tz=None):
                return cls(*fixed)

        self.original_datetime = datetime.datetime
        datetime.datetime = MockDate
        return MockDate(*fixed)

    def __exit__(self, *args, **kwargs):
        datetime.datetime = self.original_datetime


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        schedule.clear()

    def test_unit_properties(self):
        assert every().seconds.unit == "seconds"
        assert every().minutes.unit == "minutes"
        assert every().hours.unit == "hours"
        assert every().days.unit == "days"
        assert every().weeks.unit == "weeks"
        job_instance = schedule.Job(interval=2)
        for name in ("second", "minute", "hour", "day", "week"):
            with self.assertRaises(IntervalError):
                getattr(job_instance, name)

    def test_job_func_args_are_passed_on(self):
        mock_job = make_mock_job()
        every().second.do(mock_job, 1, 2, "three", foo=23, bar={})
        schedule.run_all()
        mock_job.assert_called_once_with(1, 2, "three", foo=23, bar={})

    def test_tag_type_enforcement(self):
        job1 = every().second.do(make_mock_job(name="job1"))
        self.assertRaises(TypeError, job1.tag, {})
        self.assertRaises(TypeError, job1.tag, 1, "a", [])
        job1.tag(0, "a", True)
        assert len(job1.tags) == 3

    def test_get_by_tag(self):
        every().second.do(make_mock_job()).tag("job1", "tag1")
        every().second.do(make_mock_job()).tag("job2", "tag2", "tag4")
        every().second.do(make_mock_job()).tag("job3", "tag3", "tag4")

        jobs = schedule.get_jobs()
        assert len(jobs) == 3
        assert {"job1", "job2", "job3"}.issubset(
            {*jobs[0].tags, *jobs[1].tags, *jobs[2].tags}
        )
        jobs = schedule.get_jobs("tag1")
        assert len(jobs) == 1
        assert "job1" in jobs[0].tags
        jobs = schedule.get_jobs("tag4")
        assert len(jobs) == 2
        assert "job1" not in {*jobs[0].tags, *jobs[1].tags}
        assert len(schedule.get_jobs("tag5")) == 0
        schedule.clear()
        assert len(schedule.jobs) == 0

    def test_clear_by_tag(self):
        every().second.do(make_mock_job(name="job1")).tag("tag1")
        every().second.do(make_mock_job(name="job2")).tag("tag1", "tag2")
        every().second.do(make_mock_job(name="job3")).tag(
            "tag3", "tag3", "tag3", "tag2"
        )
        assert len(schedule.jobs) == 3
        schedule.run_all()
        assert len(schedule.jobs) == 3
        schedule.clear("tag3")
        assert len(schedule.jobs) == 2
        schedule.clear("tag1")
        assert len(schedule.jobs) == 0
        every().second.do(make_mock_job(name="job1"))
        every().second.do(make_mock_job(name="job2"))
        every().second.do(make_mock_job(name="job3"))
        schedule.clear()
        assert len(schedule.jobs) == 0

    def test_cancel_job(self):
        def stop_job():
            return schedule.CancelJob

        mock_job = make_mock_job()
        every().second.do(stop_job)
        mj = every().second.do(mock_job)
        assert len(schedule.jobs) == 2

        schedule.run_all()
        assert len(schedule.jobs) == 1
        assert schedule.jobs[0] == mj

        schedule.cancel_job("Not a job")
        assert len(schedule.jobs) == 1
        schedule.default_scheduler.cancel_job("Not a job")
        assert len(schedule.jobs) == 1

        schedule.cancel_job(mj)
        assert len(schedule.jobs) == 0

    def test_cancel_jobs(self):
        def stop_job():
            return schedule.CancelJob

        every().second.do(stop_job)
        every().second.do(stop_job)
        every().second.do(stop_job)
        assert len(schedule.jobs) == 3
        schedule.run_all()
        assert len(schedule.jobs) == 0

    def test_next_run_property(self):
        original_datetime = datetime.datetime
        with mock_datetime(2010, 1, 6, 13, 16):
            hourly_job = make_mock_job("hourly")
            daily_job = make_mock_job("daily")
            every().day.do(daily_job)
            every().hour.do(hourly_job)
            assert len(schedule.jobs) == 2
            assert schedule.next_run() == original_datetime(2010, 1, 6, 14, 16)

    def test_idle_seconds(self):
        assert schedule.default_scheduler.next_run is None
        assert schedule.idle_seconds() is None

        mock_job = make_mock_job()
        with mock_datetime(2020, 12, 9, 21, 46):
            job = every().hour.do(mock_job)
            assert schedule.idle_seconds() == 60 * 60
            schedule.cancel_job(job)
            assert schedule.next_run() is None
            assert schedule.idle_seconds() is None

    def test_run_all_with_decorator(self):
        mock_job = make_mock_job()

        @repeat(every().minute)
        def job1():
            mock_job()

        @repeat(every().hour)
        def job2():
            mock_job()

        @repeat(every().day.at("11:00"))
        def job3():
            mock_job()

        schedule.run_all()
        assert mock_job.call_count == 3

    def test_run_all_with_decorator_args(self):
        mock_job = make_mock_job()

        @repeat(every().minute, 1, 2, "three", foo=23, bar={})
        def job(*args, **kwargs):
            mock_job(*args, **kwargs)

        schedule.run_all()
        mock_job.assert_called_once_with(1, 2, "three", foo=23, bar={})

    def test_run_all_with_decorator_defaultargs(self):
        mock_job = make_mock_job()

        @repeat(every().minute)
        def job(nothing=None):
            mock_job(nothing)

        schedule.run_all()
        mock_job.assert_called_once_with(None)

    def test_decorator_returns_original_function(self):
        def job():
            pass

        assert repeat(every().minute)(job) is job

    def test_time_units_errors(self):
        job_instance = schedule.Job(interval=2)
        for day in schedule.WEEKDAYS:
            with self.assertRaisesRegex(
                IntervalError,
                (
                    r"Scheduling \.{0}\(\) jobs is only allowed for weekly jobs\. "
                    r"Using \.{0}\(\) on a job scheduled to run every 2 or more "
                    r"weeks is not supported\."
                ).format(day),
            ):
                getattr(job_instance, day)

        job_instance.unit = "foo"
        self.assertRaises(ScheduleValueError, job_instance.at, "1:0:0")
        self.assertRaises(ScheduleValueError, job_instance._schedule_next_run)
        job_instance.unit = "days"
        job_instance.start_day = 1
        self.assertRaises(ScheduleValueError, job_instance._schedule_next_run)
        job_instance.unit = "weeks"
        job_instance.start_day = "bar"
        self.assertRaises(ScheduleValueError, job_instance._schedule_next_run)
        job_instance.unit = "days"
        for bad in ("25:00:00", "00:61:00", "00:00:61", "25:0:0", "0:61:0", "0:0:61"):
            self.assertRaises(ScheduleValueError, job_instance.at, bad)
        job_instance.latest = 1
        self.assertRaises(ScheduleError, job_instance._schedule_next_run)
        job_instance.latest = 3
        self.assertRaises(ScheduleError, job_instance._schedule_next_run)

    def test_latest_below_interval_raises_without_other_errors(self):
        job = every(2).days
        job.latest = 1
        self.assertRaises(ScheduleError, job._schedule_next_run)

    def test_run_every_weekday_at_specific_time_today(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):  # Wednesday
            every().wednesday.at("14:12").do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 6, 14, 16):
            schedule.run_pending()
            assert mock_job.call_count == 1

    def test_run_every_weekday_at_specific_time_past_today(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):
            every().wednesday.at("13:15").do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 13, 13, 14):
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 13, 13, 16):
            schedule.run_pending()
            assert mock_job.call_count == 1

    def test_weekday_without_at_is_upcoming_day(self):
        with mock_datetime(2010, 1, 6, 13, 16):  # Wednesday
            job = every().monday.do(make_mock_job())
            assert job.next_run == datetime.datetime(2010, 1, 11, 13, 16)

    def test_run_every_n_days_at_specific_time(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 11, 29):
            every(2).days.at("11:30").do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        for moment, count in [
            ((2010, 1, 6, 11, 31), 0),
            ((2010, 1, 7, 11, 31), 0),
            ((2010, 1, 8, 11, 29), 0),
            ((2010, 1, 8, 11, 31), 1),
            ((2010, 1, 10, 11, 31), 2),
        ]:
            with mock_datetime(*moment):
                schedule.run_pending()
                assert mock_job.call_count == count, moment

    def test_at_hourly_and_minutely_formats(self):
        with mock_datetime(2010, 1, 6, 13, 16):
            assert every().hour.at(":30").do(make_mock_job()).next_run == (
                datetime.datetime(2010, 1, 6, 13, 30)
            )
            assert every().hour.at("10:15").do(make_mock_job()).next_run == (
                datetime.datetime(2010, 1, 6, 14, 10, 15)
            )
            assert every().minute.at(":30").do(make_mock_job()).next_run == (
                datetime.datetime(2010, 1, 6, 13, 16, 30)
            )

    def test_time_range(self):
        with mock_datetime(2014, 6, 28, 12, 0):
            mock_job = make_mock_job()
            minutes = {
                every(5).to(30).minutes.do(mock_job).next_run.minute
                for i in range(100)
            }
            assert len(minutes) > 1
            assert min(minutes) >= 5
            assert max(minutes) <= 30

    def test_until_time(self):
        mock_job = make_mock_job()
        with mock_datetime(2020, 1, 1, 10, 0, 0) as m:
            assert every().day.until(datetime.datetime(3000, 1, 1, 20, 30)).do(
                mock_job
            ).cancel_after == datetime.datetime(3000, 1, 1, 20, 30, 0)
            assert every().day.until(datetime.time(12, 30, 50)).do(
                mock_job
            ).cancel_after == m.replace(hour=12, minute=30, second=50, microsecond=0)
            assert every().day.until(
                datetime.timedelta(days=40, hours=5, minutes=12, seconds=42)
            ).do(mock_job).cancel_after == datetime.datetime(2020, 2, 10, 15, 12, 42)
            assert every().day.until("10:30").do(mock_job).cancel_after == m.replace(
                hour=10, minute=30, second=0, microsecond=0
            )
            assert every().day.until("10:30:50").do(mock_job).cancel_after == m.replace(
                hour=10, minute=30, second=50, microsecond=0
            )
            assert every().day.until("3000-01-01 10:30").do(
                mock_job
            ).cancel_after == datetime.datetime(3000, 1, 1, 10, 30, 0)
            assert every().day.until("3000-01-01 10:30:50").do(
                mock_job
            ).cancel_after == datetime.datetime(3000, 1, 1, 10, 30, 50)

        self.assertRaises(TypeError, every().day.until, 123)
        self.assertRaises(ScheduleValueError, every().day.until, "123")
        self.assertRaises(ScheduleValueError, every().day.until, "01-01-3000")
        self.assertRaises(
            ScheduleValueError,
            every().day.until,
            datetime.datetime(2019, 12, 31, 23, 59),
        )
        self.assertRaises(
            ScheduleValueError, every().day.until, datetime.timedelta(minutes=-1)
        )
        one_hour_ago = datetime.datetime.now() - datetime.timedelta(hours=1)
        self.assertRaises(ScheduleValueError, every().day.until, one_hour_ago)

        schedule.clear()
        with mock_datetime(2020, 1, 1, 11, 35, 10):
            mock_job.reset_mock()
            every(5).seconds.until(datetime.time(11, 35, 20)).do(mock_job)
            with mock_datetime(2020, 1, 1, 11, 35, 15):
                schedule.run_pending()
                assert mock_job.call_count == 1
                assert len(schedule.jobs) == 1
            with mock_datetime(2020, 1, 1, 11, 35, 20):
                schedule.run_all()
                assert mock_job.call_count == 2
                assert len(schedule.jobs) == 0

        schedule.clear()
        with mock_datetime(2020, 1, 1, 11, 35, 10):
            mock_job.reset_mock()
            every(5).seconds.until(datetime.time(11, 35, 20)).do(mock_job)
            with mock_datetime(2020, 1, 1, 11, 35, 50):
                schedule.run_pending()
                assert mock_job.call_count == 0
                assert len(schedule.jobs) == 0

    def test_at_with_timezone(self):
        import pytz

        with mock_datetime(2022, 6, 1, 12, 0):
            job = every().day.at("10:30", "UTC").do(make_mock_job())
            # Expected: the next 10:30 UTC, expressed as local naive time.
            now_utc = datetime.datetime.now().astimezone(pytz.utc)
            target = now_utc.replace(hour=10, minute=30, second=0, microsecond=0)
            if target <= now_utc:
                target += datetime.timedelta(days=1)
            expected = target.astimezone().replace(tzinfo=None)
            assert job.next_run == expected
            assert job.at_time_zone is pytz.utc

            job2 = every().day.at("10:30", pytz.timezone("Asia/Tokyo"))
            assert job2.at_time_zone.zone == "Asia/Tokyo"

        self.assertRaises(ScheduleValueError, every().day.at, "10:30", "Not/AZone")
        self.assertRaises(TypeError, every().day.at, "10:30", 5)

    def test_module_exports(self):
        from schedule import (  # noqa: F401
            IntervalError,
            ScheduleError,
            ScheduleValueError,
            every,
            repeat,
        )

        assert isinstance(schedule.__version__, str)
        assert issubclass(IntervalError, ScheduleValueError)
        assert issubclass(ScheduleValueError, ScheduleError)
