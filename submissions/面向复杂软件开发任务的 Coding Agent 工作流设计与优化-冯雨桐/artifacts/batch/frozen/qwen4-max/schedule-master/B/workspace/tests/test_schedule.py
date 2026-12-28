"""
Test suite for the schedule library.

Covers the contract matrix C1-C12: time units and interval errors,
specific time points, weekday scheduling, randomized time ranges,
tags, cancellation/clearing, next_run/idle_seconds tracking, .until()
deadlines, the @repeat decorator, timezone handling and the public API.
"""

import contextlib
import datetime
import os
import unittest
from unittest import mock

import pytest

import schedule
from schedule import (
    CancelJob,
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


@contextlib.contextmanager
def mock_datetime(target, *args, **kwargs):
    """
    Freeze schedule's clock at ``datetime.datetime(target, *args, **kwargs)``.

    Patches ``schedule.datetime`` so that ``datetime.datetime.now()`` inside
    the library returns the fixed moment, while constructor calls and
    timedelta arithmetic keep working with the real stdlib types.
    """
    original_datetime = datetime.datetime
    frozen = original_datetime(target, *args, **kwargs)
    with mock.patch("schedule.datetime") as m:
        m.datetime.now.return_value = frozen
        m.datetime.side_effect = lambda *a, **kw: original_datetime(*a, **kw)
        m.timedelta.side_effect = lambda *a, **kw: datetime.timedelta(*a, **kw)
        m.replace.side_effect = frozen.replace
        yield m


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        schedule.clear()

    def tearDown(self):
        schedule.clear()

    # ------------------------------------------------------------------
    # C1: time units and interval errors
    # ------------------------------------------------------------------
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
                    r"Scheduling \.%s\(\) jobs is only allowed for weekly jobs\. "
                    r"Using \.%s\(\) on a job scheduled to run every 2 or more "
                    r"weeks is not supported\." % (day, day)
                ),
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

    def test_singular_units_with_interval_one(self):
        assert every().second.unit == "seconds"
        assert every().minute.unit == "minutes"
        assert every().hour.unit == "hours"
        assert every().day.unit == "days"
        assert every().week.unit == "weeks"
        assert every().monday.start_day == "monday"
        assert every().sunday.start_day == "sunday"
        assert every().monday.unit == "weeks"

    # ------------------------------------------------------------------
    # Basic periodic execution: every minute / hour / day
    # ------------------------------------------------------------------
    def test_run_every_minute(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):
            every().minute.do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 6, 13, 17):
            schedule.run_pending()
            assert mock_job.call_count == 1
        with mock_datetime(2010, 1, 6, 13, 18):
            schedule.run_pending()
            assert mock_job.call_count == 2

    def test_run_every_hour(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):
            every().hour.do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 6, 14, 16):
            schedule.run_pending()
            assert mock_job.call_count == 1

    def test_run_every_day(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):
            every().day.do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 7, 13, 16):
            schedule.run_pending()
            assert mock_job.call_count == 1

    # ------------------------------------------------------------------
    # C2: specific time points
    # ------------------------------------------------------------------
    def test_daily_at_specific_time(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 11, 29):
            job = every().day.at("10:30").do(mock_job)
            assert job.next_run == datetime.datetime(2010, 1, 7, 10, 30)
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 7, 10, 29):
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 7, 10, 31):
            schedule.run_pending()
            assert mock_job.call_count == 1

    def test_hourly_and_minutely_at(self):
        with mock_datetime(2010, 1, 6, 13, 16):
            hourly = every().hour.at(":30").do(make_mock_job())
            assert hourly.next_run == datetime.datetime(2010, 1, 6, 14, 30)
            minutely = every().minute.at(":17").do(make_mock_job())
            assert minutely.next_run == datetime.datetime(2010, 1, 6, 13, 17, 17)

    def test_at_invalid_arguments(self):
        self.assertRaises(TypeError, every().day.at, 123)
        self.assertRaises(ScheduleValueError, every().hour.at, "61:15")
        self.assertRaises(ScheduleValueError, every().minute.at, "10:30")

    # ------------------------------------------------------------------
    # C3: weekday scheduling
    # ------------------------------------------------------------------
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

    def test_run_every_weekday_other_day(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):  # Wednesday
            job = every().friday.at("09:00").do(mock_job)
            assert job.next_run == datetime.datetime(2010, 1, 8, 9, 0)

    # ------------------------------------------------------------------
    # C4: anchored n-day cadence at a specific time
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # C5: randomized intervals via .to()
    # ------------------------------------------------------------------
    def test_time_range(self):
        with mock_datetime(2014, 6, 28, 12, 0):
            mock_job = make_mock_job()

            # Choose a sample size large enough that it's unlikely the
            # same value will be chosen each time.
            minutes = set(
                [
                    every(5).to(30).minutes.do(mock_job).next_run.minute
                    for i in range(100)
                ]
            )

            assert len(minutes) > 1
            assert min(minutes) >= 5
            assert max(minutes) <= 30

    def test_time_range_equal_bounds(self):
        with mock_datetime(2014, 6, 28, 12, 0):
            job = every(5).to(5).minutes.do(make_mock_job())
            assert job.next_run == datetime.datetime(2014, 6, 28, 12, 5)

    def test_to_validation(self):
        self.assertRaises(ScheduleValueError, every().minute.to, 0)
        self.assertRaises(ScheduleValueError, every().minute.to, "a")
        job = every(5).minutes
        job.latest = 4
        self.assertRaises(ScheduleError, job._schedule_next_run)

    # ------------------------------------------------------------------
    # C6: job arguments
    # ------------------------------------------------------------------
    def test_job_func_args_are_passed_on(self):
        mock_job = make_mock_job()
        every().second.do(mock_job, 1, 2, "three", foo=23, bar={})
        schedule.run_all()
        mock_job.assert_called_once_with(1, 2, "three", foo=23, bar={})

    # ------------------------------------------------------------------
    # C7: tags
    # ------------------------------------------------------------------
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

        # Test None input yields all 3
        jobs = schedule.get_jobs()
        assert len(jobs) == 3
        assert {"job1", "job2", "job3"}.issubset(
            {*jobs[0].tags, *jobs[1].tags, *jobs[2].tags}
        )

        # Test each 1:1 tag:job
        jobs = schedule.get_jobs("tag1")
        assert len(jobs) == 1
        assert "job1" in jobs[0].tags

        # Test multiple jobs found.
        jobs = schedule.get_jobs("tag4")
        assert len(jobs) == 2
        assert "job1" not in {*jobs[0].tags, *jobs[1].tags}

        # Test no tag.
        jobs = schedule.get_jobs("tag5")
        assert len(jobs) == 0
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

    # ------------------------------------------------------------------
    # C8: cancellation and clearing
    # ------------------------------------------------------------------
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

    def test_cancel_job_instance_return(self):
        every().second.do(lambda: CancelJob())
        schedule.run_all()
        assert len(schedule.jobs) == 0

    # ------------------------------------------------------------------
    # C9: next_run / idle_seconds tracking
    # ------------------------------------------------------------------
    def test_next_run_property(self):
        original_datetime = datetime.datetime
        with mock_datetime(2010, 1, 6, 13, 16):
            hourly_job = make_mock_job("hourly")
            daily_job = make_mock_job("daily")
            every().day.do(daily_job)
            every().hour.do(hourly_job)
            assert len(schedule.jobs) == 2
            # Make sure the hourly job is first
            assert schedule.next_run() == original_datetime(2010, 1, 6, 14, 16)

    def test_next_run_with_tag(self):
        with mock_datetime(2010, 1, 6, 13, 16):
            every().day.do(make_mock_job()).tag("daily")
            every().hour.do(make_mock_job()).tag("hourly")
            assert schedule.default_scheduler.get_next_run("daily") == (
                datetime.datetime(2010, 1, 7, 13, 16)
            )
            assert schedule.default_scheduler.get_next_run("nope") is None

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

    def test_last_run_tracking(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 13, 16):
            job = every().hour.do(mock_job)
            assert job.last_run is None
        with mock_datetime(2010, 1, 6, 14, 16):
            schedule.run_pending()
            assert job.last_run == datetime.datetime(2010, 1, 6, 14, 16)
            assert job.next_run == datetime.datetime(2010, 1, 6, 15, 16)

    # ------------------------------------------------------------------
    # C10: .until() deadlines
    # ------------------------------------------------------------------
    def test_until_time(self):
        mock_job = make_mock_job()
        # Check argument parsing
        with mock_datetime(2020, 1, 1, 10, 0, 0) as m:
            assert every().day.until(datetime.datetime(3000, 1, 1, 20, 30)).do(
                mock_job
            ).cancel_after == datetime.datetime(3000, 1, 1, 20, 30, 0)
            assert every().day.until(datetime.datetime(3000, 1, 1, 20, 30, 50)).do(
                mock_job
            ).cancel_after == datetime.datetime(3000, 1, 1, 20, 30, 50)
            assert every().day.until(datetime.time(12, 30)).do(
                mock_job
            ).cancel_after == m.replace(hour=12, minute=30, second=0, microsecond=0)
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
            assert every().day.until(datetime.datetime(3000, 1, 1, 10, 30, 50)).do(
                mock_job
            ).cancel_after == datetime.datetime(3000, 1, 1, 10, 30, 50)

        # Invalid argument types
        self.assertRaises(TypeError, every().day.until, 123)
        self.assertRaises(ScheduleValueError, every().day.until, "123")
        self.assertRaises(ScheduleValueError, every().day.until, "01-01-3000")

        # Using .until() with moments in the past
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

        # Unschedule job after next_run passes the deadline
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

        # Unschedule job because current execution time has passed deadline
        schedule.clear()
        with mock_datetime(2020, 1, 1, 11, 35, 10):
            mock_job.reset_mock()
            every(5).seconds.until(datetime.time(11, 35, 20)).do(mock_job)
            with mock_datetime(2020, 1, 1, 11, 35, 50):
                schedule.run_pending()
                assert mock_job.call_count == 0
                assert len(schedule.jobs) == 0

    # ------------------------------------------------------------------
    # C11: @repeat decorator
    # ------------------------------------------------------------------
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
        @repeat(every().minute)
        def job():
            return 42

        assert callable(job)
        assert job() == 42

    # ------------------------------------------------------------------
    # Exception handling and multiple concurrent jobs
    # ------------------------------------------------------------------
    def test_job_exception_propagates(self):
        def bad_job():
            raise RuntimeError("boom")

        every().second.do(bad_job)
        with self.assertRaises(RuntimeError):
            schedule.run_all()

    def test_multiple_jobs_run_in_next_run_order(self):
        calls = []
        with mock_datetime(2010, 1, 6, 13, 16):
            every().hour.do(lambda: calls.append("hourly"))
            every().minute.do(lambda: calls.append("minutely"))
            every().day.do(lambda: calls.append("daily"))
            assert len(schedule.jobs) == 3
        with mock_datetime(2010, 1, 6, 14, 16):
            schedule.run_pending()
        # minutely (13:17) and hourly (14:16) are due; daily is not
        assert calls == ["minutely", "hourly"]

    def test_run_all_delay(self):
        mock_job = make_mock_job()
        every().second.do(mock_job)
        every().second.do(mock_job)
        with mock.patch("schedule.time.sleep") as sleep:
            schedule.run_all(delay_seconds=3)
        assert mock_job.call_count == 2
        assert sleep.call_count == 2
        sleep.assert_called_with(3)

    # ------------------------------------------------------------------
    # C12: timezones (requires optional pytz)
    # ------------------------------------------------------------------
    def _fake_clock(self, utc_naive):
        pytz = pytest.importorskip("pytz")
        utc_aware = pytz.utc.localize(utc_naive)

        class FakeDatetime(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                if tz is None:
                    return utc_naive
                return utc_aware.astimezone(tz)

        return FakeDatetime

    def test_at_time_with_timezone(self):
        pytz = pytest.importorskip("pytz")
        tz = pytz.timezone("Europe/Berlin")
        fake = self._fake_clock(datetime.datetime(2020, 1, 1, 12, 0))
        with mock.patch("schedule.datetime") as m:
            m.datetime = fake
            m.timedelta = datetime.timedelta
            m.time = datetime.time
            mock_job = make_mock_job()
            # 12:00 UTC == 13:00 in Berlin (CET, UTC+1)
            job = every().day.at("14:00", tz="Europe/Berlin").do(mock_job)
            expected = tz.localize(datetime.datetime(2020, 1, 2, 14, 0))
            assert job.next_run == expected
            assert job.next_run.utcoffset() == datetime.timedelta(hours=1)
            schedule.run_pending()
            assert mock_job.call_count == 0

    def test_at_time_timezone_dst_transition(self):
        pytz = pytest.importorskip("pytz")
        tz = pytz.timezone("Europe/Berlin")
        # March 28 2020 is still CET; DST starts in the night to March 29.
        fake = self._fake_clock(datetime.datetime(2020, 3, 28, 12, 0))
        with mock.patch("schedule.datetime") as m:
            m.datetime = fake
            m.timedelta = datetime.timedelta
            m.time = datetime.time
            job = every().day.at("10:30", tz="Europe/Berlin").do(make_mock_job())
            expected = tz.localize(datetime.datetime(2020, 3, 29, 10, 30))
            assert job.next_run == expected
            # After the transition Berlin is CEST (UTC+2)
            assert job.next_run.utcoffset() == datetime.timedelta(hours=2)

    def test_invalid_timezone(self):
        pytest.importorskip("pytz")
        self.assertRaises(
            ScheduleValueError, every().day.at, "10:30", "Not/AZone"
        )

    # ------------------------------------------------------------------
    # Public API / packaging surface
    # ------------------------------------------------------------------
    def test_public_api_and_version(self):
        assert isinstance(schedule.__version__, str) and schedule.__version__
        assert issubclass(ScheduleValueError, ScheduleError)
        assert issubclass(IntervalError, ScheduleValueError)
        assert schedule.default_scheduler is not None
        assert schedule.jobs is schedule.default_scheduler.jobs
        assert os.path.exists(
            os.path.join(os.path.dirname(schedule.__file__), "py.typed")
        )

    def test_job_repr_and_str(self):
        job = every().day.at("10:30").do(make_mock_job("myjob"))
        assert "myjob" in repr(job)
        assert "10:30" in repr(job)
        assert "myjob" in str(job)
        unconfigured = schedule.Job(interval=1)
        assert "[None]" in repr(unconfigured)

    def test_standalone_scheduler(self):
        scheduler = schedule.Scheduler()
        mock_job = make_mock_job()
        scheduler.every().second.do(mock_job)
        assert len(scheduler.jobs) == 1
        assert len(schedule.jobs) == 0
        scheduler.run_all()
        mock_job.assert_called_once()
        scheduler.clear()
        assert scheduler.jobs == []

    def test_job_without_scheduler_registers_default(self):
        job = schedule.Job(interval=1)
        job.second.do(make_mock_job())
        assert job.scheduler is schedule.default_scheduler
        assert job in schedule.jobs


if __name__ == "__main__":
    unittest.main()
