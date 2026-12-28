"""Tests for the schedule package (contract rows C1-C12)."""
import contextlib
import datetime
import unittest
from unittest import mock

import pytz

import schedule
from schedule import (
    CancelJob,
    IntervalError,
    ScheduleError,
    ScheduleValueError,
    every,
    repeat,
)

REAL_DATETIME = datetime.datetime


@contextlib.contextmanager
def mock_datetime(year, month, day, hour, minute, second=0):
    """Freeze ``schedule.datetime.datetime.now()`` at the given local time.

    ``now(tz)`` converts the frozen local time into ``tz`` using the host's
    local zone, which matches how the library converts back.
    """
    frozen = REAL_DATETIME(year, month, day, hour, minute, second)

    class MockDate(REAL_DATETIME):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return cls(year, month, day, hour, minute, second)
            return frozen.astimezone(tz)

    with mock.patch("schedule.datetime") as patched:
        patched.datetime = MockDate
        patched.time = datetime.time
        patched.timedelta = datetime.timedelta
        patched.tzinfo = datetime.tzinfo
        yield frozen


def make_mock_job(name=None):
    job = mock.Mock()
    job.__name__ = name or "job"
    return job


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        schedule.clear()

    def tearDown(self):
        schedule.clear()

    # C1, C2, C4 ------------------------------------------------------
    def test_time_units(self):
        assert every().seconds.unit == "seconds"
        assert every().minutes.unit == "minutes"
        assert every().hours.unit == "hours"
        assert every().days.unit == "days"
        assert every().weeks.unit == "weeks"

        job_instance = schedule.Job(interval=2)
        for name in ("minute", "hour", "day", "week"):
            with self.assertRaises(IntervalError):
                getattr(job_instance, name)
        for name in (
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
                r"Scheduling \.{0}\(\) jobs is only allowed for weekly jobs\. "
                r"Using \.{0}\(\) on a job scheduled to run every 2 or more "
                r"weeks is not supported\.".format(name),
            ):
                getattr(job_instance, name)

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

    def test_singular_units_with_interval_one(self):
        assert every().second.unit == "seconds"
        assert every().minute.unit == "minutes"
        assert every().hour.unit == "hours"
        assert every().day.unit == "days"
        assert every().week.unit == "weeks"

    def test_at_rejects_non_string_and_bad_unit(self):
        self.assertRaises(TypeError, every().day.at, 1030)
        self.assertRaises(ScheduleValueError, every().second.at, ":30")
        self.assertRaises(ScheduleValueError, every().day.at, "10")
        self.assertRaises(ScheduleValueError, every().day.at, "a:b")

    # C3 --------------------------------------------------------------
    def test_basic_units_run_pending(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 12, 0, 0):
            every().minute.do(mock_job)
            every().hour.do(mock_job)
            every().day.do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 6, 12, 1, 0):
            schedule.run_pending()
            assert mock_job.call_count == 1
        with mock_datetime(2010, 1, 6, 13, 0, 0):
            schedule.run_pending()
            assert mock_job.call_count == 3  # minute + hour, no catch-up
        with mock_datetime(2010, 1, 7, 13, 0, 0):
            schedule.run_pending()
            assert mock_job.call_count == 6

    def test_run_daily_at_specific_time(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 10, 0):
            every().day.at("10:30").do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        with mock_datetime(2010, 1, 6, 10, 31):
            schedule.run_pending()
            assert mock_job.call_count == 1
        with mock_datetime(2010, 1, 6, 23, 0):
            schedule.run_pending()
            assert mock_job.call_count == 1
        with mock_datetime(2010, 1, 7, 10, 31):
            schedule.run_pending()
            assert mock_job.call_count == 2

    def test_run_daily_at_time_already_passed_waits_for_tomorrow(self):
        with mock_datetime(2010, 1, 6, 12, 0):
            job = every().day.at("10:30").do(make_mock_job())
            assert job.next_run == REAL_DATETIME(2010, 1, 7, 10, 30)

    def test_run_hourly_and_minute_at(self):
        with mock_datetime(2010, 1, 6, 12, 10, 0):
            hourly = every().hour.at(":30").do(make_mock_job())
            assert hourly.next_run == REAL_DATETIME(2010, 1, 6, 12, 30, 0)
            minutely = every().minute.at(":45").do(make_mock_job())
            assert minutely.next_run == REAL_DATETIME(2010, 1, 6, 12, 10, 45)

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

    def test_run_every_n_days_at_specific_time(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 11, 29):
            every(2).days.at("11:30").do(mock_job)
            schedule.run_pending()
            assert mock_job.call_count == 0
        for when, expected in [
            ((2010, 1, 6, 11, 31), 0),
            ((2010, 1, 7, 11, 31), 0),
            ((2010, 1, 8, 11, 29), 0),
            ((2010, 1, 8, 11, 31), 1),
            ((2010, 1, 10, 11, 31), 2),
        ]:
            with mock_datetime(*when):
                schedule.run_pending()
                assert mock_job.call_count == expected, when

    def test_missed_runs_are_not_caught_up(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 12, 0):
            every().minute.do(mock_job)
        with mock_datetime(2010, 1, 6, 13, 0):
            schedule.run_pending()
            assert mock_job.call_count == 1

    # C5 --------------------------------------------------------------
    def test_time_range(self):
        with mock_datetime(2014, 6, 28, 12, 0):
            mock_job = make_mock_job()
            minutes = set(
                every(5).to(30).minutes.do(mock_job).next_run.minute
                for _ in range(100)
            )
            assert len(minutes) > 1
            assert min(minutes) >= 5
            assert max(minutes) <= 30

    # C6 --------------------------------------------------------------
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

        # get_jobs returns a copy
        schedule.get_jobs().clear()
        assert len(schedule.jobs) == 3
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

    # C7 --------------------------------------------------------------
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
        every().second.do(lambda: CancelJob())
        schedule.run_all()
        assert len(schedule.jobs) == 0

    # C8 --------------------------------------------------------------
    def test_next_run_property(self):
        with mock_datetime(2010, 1, 6, 13, 16):
            every().day.do(make_mock_job("daily"))
            every().hour.do(make_mock_job("hourly"))
            assert len(schedule.jobs) == 2
            assert schedule.next_run() == REAL_DATETIME(2010, 1, 6, 14, 16)

    def test_next_run_by_tag(self):
        with mock_datetime(2010, 1, 6, 13, 16):
            every().day.do(make_mock_job()).tag("daily")
            every().hour.do(make_mock_job()).tag("hourly")
            assert schedule.next_run("daily") == REAL_DATETIME(2010, 1, 7, 13, 16)
            assert schedule.next_run("missing") is None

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

    def test_last_run_and_next_run_update_after_run(self):
        mock_job = make_mock_job()
        with mock_datetime(2010, 1, 6, 12, 0):
            job = every().hour.do(mock_job)
            assert job.last_run is None
        with mock_datetime(2010, 1, 6, 13, 5):
            schedule.run_pending()
            assert job.last_run == REAL_DATETIME(2010, 1, 6, 13, 5)
            assert job.next_run == REAL_DATETIME(2010, 1, 6, 14, 5)

    def test_repr_and_str(self):
        job = every().hour.do(make_mock_job("myjob"), 1, x=2)
        assert "myjob" in repr(job) and "myjob" in str(job)
        assert "not yet bound" in repr(every().hour)

    # C9 --------------------------------------------------------------
    def test_until_time(self):
        mock_job = make_mock_job()
        with mock_datetime(2020, 1, 1, 10, 0, 0) as m:
            assert every().day.until(datetime.datetime(3000, 1, 1, 20, 30)).do(
                mock_job
            ).cancel_after == datetime.datetime(3000, 1, 1, 20, 30, 0)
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

    # C10 -------------------------------------------------------------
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
        assert callable(job1) and job1.__name__ == "job1"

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

    # C11 -------------------------------------------------------------
    def _expected_local(self, frozen, tz, hour, minute):
        """Next occurrence of hour:minute in ``tz`` as naive local time."""
        local_now = pytz.utc.localize(
            frozen.astimezone(pytz.utc).replace(tzinfo=None)
        ).astimezone(tz)
        target = tz.localize(
            local_now.replace(
                tzinfo=None, hour=hour, minute=minute, second=0, microsecond=0
            )
        )
        if target <= local_now:
            target = tz.localize(target.replace(tzinfo=None) + datetime.timedelta(days=1))
        return target.astimezone().replace(tzinfo=None)

    def test_at_with_time_zone_name(self):
        for zone in ("Europe/Berlin", "America/New_York", "Asia/Tokyo"):
            tz = pytz.timezone(zone)
            with mock_datetime(2020, 6, 15, 12, 0) as frozen:
                job = every().day.at("10:30", zone).do(make_mock_job())
                assert job.next_run == self._expected_local(frozen, tz, 10, 30), zone
            schedule.clear()

    def test_at_with_time_zone_object(self):
        tz = pytz.timezone("Europe/Berlin")
        with mock_datetime(2020, 1, 15, 12, 0) as frozen:
            job = every().day.at("10:30", tz).do(make_mock_job())
            assert job.next_run == self._expected_local(frozen, tz, 10, 30)

    def test_time_zone_weekly(self):
        tz = pytz.timezone("Asia/Tokyo")
        with mock_datetime(2020, 6, 15, 12, 0):
            job = every().monday.at("09:00", tz).do(make_mock_job())
            tokyo = job.next_run.astimezone().astimezone(tz)
            assert tokyo.weekday() == 0
            assert (tokyo.hour, tokyo.minute) == (9, 0)

    def test_time_zone_errors(self):
        self.assertRaises(ScheduleValueError, every().day.at, "10:30", "Nope/Zone")
        self.assertRaises(ScheduleValueError, every().hour.at, ":30", "Europe/Berlin")
        self.assertRaises(ScheduleValueError, every().minute.at, ":30", "Europe/Berlin")
        self.assertRaises(TypeError, every().day.at, "10:30", 5)

    # C12 -------------------------------------------------------------
    def test_multiple_jobs_run_in_next_run_order(self):
        order = []
        with mock_datetime(2010, 1, 6, 12, 0):
            every(3).minutes.do(lambda: order.append("c"))
            every(1).minutes.do(lambda: order.append("a"))
            every(2).minutes.do(lambda: order.append("b"))
        with mock_datetime(2010, 1, 6, 12, 10):
            schedule.run_pending()
        assert order == ["a", "b", "c"]

    def test_job_exception_propagates(self):
        def boom():
            raise RuntimeError("boom")

        every().second.do(boom)
        with self.assertRaises(RuntimeError):
            schedule.run_all()

    def test_run_all_delay(self):
        every().second.do(make_mock_job())
        every().second.do(make_mock_job())
        with mock.patch("schedule.time.sleep") as sleep:
            schedule.run_all(delay_seconds=3)
        assert sleep.call_count == 2
        sleep.assert_called_with(3)

    def test_do_without_scheduler_raises(self):
        self.assertRaises(ScheduleError, schedule.Job(1).seconds.do, make_mock_job())

    def test_custom_scheduler_is_independent(self):
        s = schedule.Scheduler()
        mock_job = make_mock_job()
        s.every().second.do(mock_job)
        assert len(s.jobs) == 1 and len(schedule.jobs) == 0
        s.run_all()
        assert mock_job.call_count == 1

    def test_package_api(self):
        assert isinstance(schedule.__version__, str)
        for name in schedule.__all__:
            assert hasattr(schedule, name), name
        assert schedule.jobs is schedule.default_scheduler.jobs
