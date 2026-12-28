"""Unit tests for schedule.py"""
import datetime
import functools
import os
import time
import unittest
from unittest import mock

import schedule
from schedule import (
    every,
    repeat,
    ScheduleError,
    ScheduleValueError,
    IntervalError,
)

# POSIX TZ string so tests do not depend on the machine's local zone.
TZ_BERLIN = "CET-1CEST,M3.5.0,M10.5.0/3"


def make_mock_job(name=None):
    job = mock.Mock()
    job.__name__ = name or "job"
    return job


class mock_datetime:
    """Monkey-patch datetime.datetime.now() for predictable results."""

    def __init__(self, year, month, day, hour, minute, second=0, zone=None):
        self.year = year
        self.month = month
        self.day = day
        self.hour = hour
        self.minute = minute
        self.second = second
        self.zone = zone
        self.original_datetime = None
        self.original_zone = None

    def __enter__(self):
        class MockDate(datetime.datetime):
            @classmethod
            def today(cls):
                return cls(self.year, self.month, self.day)

            @classmethod
            def now(cls, tz=None):
                mock_date = cls(
                    self.year,
                    self.month,
                    self.day,
                    self.hour,
                    self.minute,
                    self.second,
                )
                if tz:
                    return mock_date.astimezone(tz)
                return mock_date

        self.original_datetime = datetime.datetime
        datetime.datetime = MockDate

        self.original_zone = os.environ.get("TZ")
        if self.zone:
            os.environ["TZ"] = self.zone
            time.tzset()

        return MockDate(
            self.year, self.month, self.day, self.hour, self.minute, self.second
        )

    def __exit__(self, *args, **kwargs):
        datetime.datetime = self.original_datetime
        if self.zone:
            if self.original_zone is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = self.original_zone
            time.tzset()


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        schedule.clear()

    def tearDown(self):
        schedule.clear()

    # ----- package API ------------------------------------------------

    def test_public_api(self):
        assert isinstance(schedule.__version__, str)
        for name in schedule.__all__:
            assert hasattr(schedule, name), name
        assert issubclass(IntervalError, ScheduleValueError)
        assert issubclass(ScheduleValueError, ScheduleError)
        assert issubclass(ScheduleError, Exception)

    def test_job_without_scheduler_cannot_be_added(self):
        with self.assertRaises(ScheduleError):
            schedule.Job(1).seconds.do(make_mock_job())

    # ----- basic units --------------------------------------------------

    def test_singular_time_units_match_plural_units(self):
        assert every().second.unit == every().seconds.unit
        assert every().minute.unit == every().minutes.unit
        assert every().hour.unit == every().hours.unit
        assert every().day.unit == every().days.unit
        assert every().week.unit == every().weeks.unit

    def test_time_units(self):
        assert every().seconds.unit == "seconds"
        assert every().minutes.unit == "minutes"
        assert every().hours.unit == "hours"
        assert every().days.unit == "days"
        assert every().weeks.unit == "weeks"

        job_instance = schedule.Job(interval=2)
        with self.assertRaises(IntervalError):
            job_instance.minute
        with self.assertRaises(IntervalError):
            job_instance.hour
        with self.assertRaises(IntervalError):
            job_instance.day
        with self.assertRaises(IntervalError):
            job_instance.week
        for day in (
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
        ):
            with self.assertRaisesRegex(
                IntervalError,
                (
                    r"Scheduling \.{0}\(\) jobs is only allowed for weekly jobs\. "
                    r"Using \.{0}\(\) on a job scheduled to run every 2 or more "
                    r"weeks is not supported\."
                ).format(day),
            ):
                getattr(job_instance, day)

        # test an invalid unit
        job_instance.unit = "foo"
        self.assertRaises(ScheduleValueError, job_instance.at, "1:0:0")
        self.assertRaises(ScheduleValueError, job_instance._schedule_next_run)

        # test start day exists but unit is not 'weeks'
        job_instance.unit = "days"
        job_instance.start_day = 1
        self.assertRaises(ScheduleValueError, job_instance._schedule_next_run)

        # test weeks with an invalid start day
        job_instance.unit = "weeks"
        job_instance.start_day = "bar"
        self.assertRaises(ScheduleValueError, job_instance._schedule_next_run)

        # test a valid unit with invalid hours/minutes/seconds
        job_instance.unit = "days"
        self.assertRaises(ScheduleValueError, job_instance.at, "25:00:00")
        self.assertRaises(ScheduleValueError, job_instance.at, "00:61:00")
        self.assertRaises(ScheduleValueError, job_instance.at, "00:00:61")

        # test invalid time format
        self.assertRaises(ScheduleValueError, job_instance.at, "25:0:0")
        self.assertRaises(ScheduleValueError, job_instance.at, "0:61:0")
        self.assertRaises(ScheduleValueError, job_instance.at, "0:0:61")

        # test self.latest >= self.interval
        job_instance.latest = 1
        self.assertRaises(ScheduleError, job_instance._schedule_next_run)
        job_instance.latest = 3
        self.assertRaises(ScheduleError, job_instance._schedule_next_run)

    def test_latest_smaller_than_interval_is_rejected(self):
        job = schedule.Job(5, schedule.default_scheduler).seconds.to(2)
        with self.assertRaises(ScheduleError):
            job.do(make_mock_job())
        assert len(schedule.jobs) == 0

    def test_every_minute_hour_day(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 12, 0):
            minute_job = every().minute.do(mock_job)
            hour_job = every().hour.do(mock_job)
            day_job = every().day.do(mock_job)
            assert minute_job.next_run == datetime.datetime(2010, 1, 6, 12, 1)
            assert hour_job.next_run == datetime.datetime(2010, 1, 6, 13, 0)
            assert day_job.next_run == datetime.datetime(2010, 1, 7, 12, 0)
            schedule.run_pending()
            assert mock_job.call_count == 0

        with mock_datetime(2010, 1, 6, 12, 1):
            schedule.run_pending()
            assert mock_job.call_count == 1
        with mock_datetime(2010, 1, 6, 13, 0):
            schedule.run_pending()
            assert mock_job.call_count == 3
        with mock_datetime(2010, 1, 7, 12, 0):
            schedule.run_pending()
            assert mock_job.call_count == 6

    def test_run_pending_does_not_run_missed_jobs_twice(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 12, 0):
            every().minute.do(mock_job)
        with mock_datetime(2010, 1, 6, 13, 0):
            schedule.run_pending()
            schedule.run_pending()
            assert mock_job.call_count == 1

    # ----- specific times ---------------------------------------------

    def test_at_time(self):
        mock_job = make_mock_job()
        assert every().day.at("10:30").do(mock_job).next_run.hour == 10
        assert every().day.at("10:30").do(mock_job).next_run.minute == 30
        assert every().day.at("10:30:50").do(mock_job).next_run.second == 50

        self.assertRaises(ScheduleValueError, every().day.at, "2:30:000001")
        self.assertRaises(ScheduleValueError, every().day.at, "::2")
        self.assertRaises(ScheduleValueError, every().day.at, ".2")
        self.assertRaises(ScheduleValueError, every().day.at, "2")
        self.assertRaises(ScheduleValueError, every().day.at, ":2")
        self.assertRaises(ScheduleValueError, every().day.at, " 2:30:00")
        self.assertRaises(ScheduleValueError, every().do, lambda: 0)
        self.assertRaises(TypeError, every().day.at, 2)
        self.assertRaises(ScheduleValueError, every().second.at, "10:30")

    def test_at_time_hour_and_minute(self):
        with mock_datetime(2010, 1, 6, 12, 20, 30):
            mock_job = make_mock_job()
            assert every().hour.at(":30").do(mock_job).next_run == datetime.datetime(
                2010, 1, 6, 12, 30, 0
            )
            assert every().hour.at("10:15").do(mock_job).next_run == (
                datetime.datetime(2010, 1, 6, 13, 10, 15)
            )
            assert every().minute.at(":40").do(mock_job).next_run == (
                datetime.datetime(2010, 1, 6, 12, 20, 40)
            )
            assert every().minute.at(":10").do(mock_job).next_run == (
                datetime.datetime(2010, 1, 6, 12, 21, 10)
            )
            self.assertRaises(ScheduleValueError, every().hour.at, "2:30:00")
            self.assertRaises(ScheduleValueError, every().hour.at, "61:00")
            self.assertRaises(ScheduleValueError, every().minute.at, "00:30")
            self.assertRaises(ScheduleValueError, every().minute.at, ":61")

    def test_daily_at_time_today_and_tomorrow(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 10, 0):
            job = every().day.at("10:30").do(mock_job)
            assert job.next_run == datetime.datetime(2010, 1, 6, 10, 30)
        with mock_datetime(2010, 1, 6, 10, 30):
            schedule.run_pending()
            assert mock_job.call_count == 1
            assert job.next_run == datetime.datetime(2010, 1, 7, 10, 30)
        with mock_datetime(2010, 1, 6, 11, 0):
            job2 = every().day.at("10:30").do(mock_job)
            assert job2.next_run == datetime.datetime(2010, 1, 7, 10, 30)

    def test_run_every_weekday_at_specific_time_today(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):  # january 6 2010 == Wednesday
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

    def test_weekday_next_run(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):  # Wednesday
            assert every().monday.do(mock_job).next_run.day == 11
            assert every().tuesday.do(mock_job).next_run.day == 12
            assert every().wednesday.do(mock_job).next_run.day == 13
            assert every().thursday.do(mock_job).next_run.day == 7
            assert every().friday.do(mock_job).next_run.day == 8
            assert every().saturday.do(mock_job).next_run.day == 9
            assert every().sunday.do(mock_job).next_run.day == 10

    def test_run_every_n_days_at_specific_time(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 11, 29):
            every(2).days.at("11:30").do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0

        with mock_datetime(2010, 1, 6, 11, 31):
            schedule.run_pending()
            assert mock_job.call_count == 0

        with mock_datetime(2010, 1, 7, 11, 31):
            schedule.run_pending()
            assert mock_job.call_count == 0

        with mock_datetime(2010, 1, 8, 11, 29):
            schedule.run_pending()
            assert mock_job.call_count == 0

        with mock_datetime(2010, 1, 8, 11, 31):
            schedule.run_pending()
            assert mock_job.call_count == 1

        with mock_datetime(2010, 1, 10, 11, 31):
            schedule.run_pending()
            assert mock_job.call_count == 2

    # ----- time range ---------------------------------------------------

    def test_time_range(self):
        with mock_datetime(2014, 6, 28, 12, 0):
            mock_job = make_mock_job()
            minutes = set(
                [
                    every(5).to(30).minutes.do(mock_job).next_run.minute
                    for i in range(100)
                ]
            )
            assert len(minutes) > 1
            assert min(minutes) >= 5
            assert max(minutes) <= 30

    def test_time_range_repr(self):
        mock_job = make_mock_job()
        with mock_datetime(2014, 6, 28, 12, 0):
            job_repr = repr(every(5).to(30).minutes.do(mock_job))
        assert job_repr.startswith("Every 5 to 30 minutes do job()")

    # ----- arguments, tags --------------------------------------------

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

    # ----- cancellation -----------------------------------------------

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

    def test_cancel_job_returning_instance(self):
        every().second.do(lambda: schedule.CancelJob())
        schedule.run_all()
        assert len(schedule.jobs) == 0

    # ----- status -----------------------------------------------------

    def test_next_run_property(self):
        original_datetime = datetime.datetime
        with mock_datetime(2010, 1, 6, 13, 16):
            every().day.do(make_mock_job("daily"))
            every().hour.do(make_mock_job("hourly"))
            assert len(schedule.jobs) == 2
            assert schedule.next_run() == original_datetime(2010, 1, 6, 14, 16)

    def test_next_run_with_tag(self):
        with mock_datetime(2014, 6, 28, 12, 0):
            job1 = every(5).seconds.do(make_mock_job()).tag("tag1")
            every(2).hours.do(make_mock_job()).tag("tag1", "tag2")
            job3 = every(1).minutes.do(make_mock_job()).tag("tag2")
            assert schedule.next_run("tag1") == job1.next_run
            assert schedule.default_scheduler.get_next_run("tag2") == job3.next_run
            assert schedule.next_run("tag3") is None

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

    def test_last_run_and_next_run_are_tracked(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 12, 0):
            job = every(10).minutes.do(mock_job)
            assert job.last_run is None
            assert not job.should_run
        with mock_datetime(2010, 1, 6, 12, 10):
            assert job.should_run
            schedule.run_pending()
            assert job.last_run == datetime.datetime(2010, 1, 6, 12, 10)
            assert job.next_run == datetime.datetime(2010, 1, 6, 12, 20)

    def test_to_string(self):
        def job_fun():
            pass

        s = str(every().minute.do(job_fun, "foo", bar=23))
        assert s == (
            "Job(interval=1, unit=minutes, do=job_fun, "
            "args=('foo',), kwargs={'bar': 23})"
        )
        assert "functools.partial" in str(
            every().minute.do(functools.partial(job_fun))
        )

    def test_repr(self):
        def job_fun():
            pass

        with mock_datetime(2010, 1, 6, 13, 16):
            r = repr(every().day.at("10:30").do(job_fun, "foo", bar=23))
        assert r == (
            "Every 1 day at 10:30:00 do job_fun('foo', bar=23) "
            "(last run: [never], next run: 2010-01-07 10:30:00)"
        )
        assert repr(every(10)).startswith("Every 10 None do [None]")

    # ----- until ------------------------------------------------------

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

    # ----- decorators -------------------------------------------------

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
            return 42

        assert repeat(every().minute)(job) is job
        assert schedule.jobs[0].job_func.__name__ == "job"

    # ----- multiple jobs / separate schedulers --------------------------

    def test_multiple_jobs_run_in_next_run_order(self):
        calls = []
        with mock_datetime(2010, 1, 6, 12, 0):
            every(3).minutes.do(calls.append, "three")
            every(1).minutes.do(calls.append, "one")
            every(2).minutes.do(calls.append, "two")
        with mock_datetime(2010, 1, 6, 12, 5):
            schedule.run_pending()
        assert calls == ["one", "two", "three"]

    def test_run_all_with_delay(self):
        mock_job = make_mock_job()
        every().second.do(mock_job)
        every().second.do(mock_job)
        with mock.patch("schedule.time.sleep") as sleep:
            schedule.run_all(delay_seconds=2)
        assert mock_job.call_count == 2
        sleep.assert_called_with(2)

    def test_independent_schedulers(self):
        s1 = schedule.Scheduler()
        s2 = schedule.Scheduler()
        mock_job = make_mock_job()
        s1.every().second.do(mock_job)
        s2.every().second.do(mock_job).tag("x")
        assert len(s1.jobs) == 1 and len(s2.jobs) == 1
        assert len(schedule.jobs) == 0
        s2.clear("x")
        assert len(s2.jobs) == 0 and len(s1.jobs) == 1
        s1.run_all()
        assert mock_job.call_count == 1

    # ----- exceptions ---------------------------------------------------

    def test_job_exception_propagates_and_job_stays_scheduled(self):
        def failing():
            raise ValueError("boom")

        with mock_datetime(2010, 1, 6, 12, 0):
            job = every().minute.do(failing)
        with mock_datetime(2010, 1, 6, 12, 1):
            with self.assertRaises(ValueError):
                schedule.run_pending()
        assert schedule.jobs == [job]
        assert job.last_run is None

    def test_catch_exceptions_wrapper_can_cancel_job(self):
        def catch_exceptions(cancel_on_failure=False):
            def decorator(func):
                @functools.wraps(func)
                def wrapper(*args, **kwargs):
                    try:
                        return func(*args, **kwargs)
                    except Exception:
                        if cancel_on_failure:
                            return schedule.CancelJob

                return wrapper

            return decorator

        @catch_exceptions(cancel_on_failure=True)
        def bad():
            return 1 / 0

        every().second.do(bad)
        schedule.run_all()
        assert len(schedule.jobs) == 0

    # ----- time zones ---------------------------------------------------

    def test_at_time_zone(self):
        import pytz

        mock_job = make_mock_job()
        # Local zone Berlin (UTC+1 in winter): 23:15 local == 22:15 UTC
        with mock_datetime(2022, 2, 1, 23, 15, zone=TZ_BERLIN):
            # 10:30 London (UTC) tomorrow == 11:30 Berlin
            job = every().day.at("10:30", "Europe/London").do(mock_job)
            assert job.next_run == datetime.datetime(2022, 2, 2, 11, 30)
            # 23:30 London today has not passed yet: 00:30 Berlin tomorrow
            job = every().day.at("23:30", pytz.timezone("Europe/London"))
            job = job.do(mock_job)
            assert job.next_run == datetime.datetime(2022, 2, 2, 0, 30)
            # 10:30 New York (UTC-5) == 16:30 Berlin
            job = every().day.at("10:30", "America/New_York").do(mock_job)
            assert job.next_run == datetime.datetime(2022, 2, 2, 16, 30)
            # Hourly job at :30 is unaffected by whole-hour offsets
            job = every().hour.at(":30", "Asia/Tokyo").do(mock_job)
            assert job.next_run == datetime.datetime(2022, 2, 1, 23, 30)

        with mock_datetime(2022, 2, 2, 11, 30, zone=TZ_BERLIN):
            schedule.run_pending()
            assert mock_job.call_count >= 2

    def test_at_time_zone_daylight_saving(self):
        mock_job = make_mock_job()
        # Summer: Berlin is UTC+2, New York is UTC-4 -> 6h difference
        with mock_datetime(2022, 7, 1, 12, 0, zone=TZ_BERLIN):
            job = every().day.at("10:30", "America/New_York").do(mock_job)
            assert job.next_run == datetime.datetime(2022, 7, 1, 16, 30)

    def test_at_time_zone_with_half_hour_offset(self):
        mock_job = make_mock_job()
        # Kolkata is UTC+5:30; 12:00 Berlin (UTC+1) == 16:30 Kolkata
        with mock_datetime(2022, 2, 1, 12, 0, zone=TZ_BERLIN):
            job = every().day.at("17:00", "Asia/Kolkata").do(mock_job)
            assert job.next_run == datetime.datetime(2022, 2, 1, 12, 30)

    def test_invalid_time_zone(self):
        import pytz

        with self.assertRaises(pytz.exceptions.UnknownTimeZoneError):
            every().day.at("10:30", "FakeRegion/FakeCity")
        with self.assertRaises(ScheduleValueError):
            every().day.at("10:30", 43)


if __name__ == "__main__":
    unittest.main()
