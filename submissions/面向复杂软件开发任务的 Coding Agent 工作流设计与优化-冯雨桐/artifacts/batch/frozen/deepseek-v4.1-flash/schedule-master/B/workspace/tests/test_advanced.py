from __future__ import annotations

import datetime
from contextlib import contextmanager
from unittest import mock

import pytest

import schedule
from schedule import ScheduleValueError, repeat


@contextmanager
def fixed_now(year, month, day, hour, minute, second=0):
    class MockedDatetime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(year, month, day, hour, minute, second)
            return value.replace(tzinfo=tz) if tz is not None else value

    with mock.patch("schedule.datetime.datetime", MockedDatetime):
        yield


@contextmanager
def fixed_now_in_zone(year, month, day, hour, minute, timezone_name):
    pytz = pytest.importorskip("pytz")
    zone = pytz.timezone(timezone_name)

    class MockedDatetime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(year, month, day, hour, minute)
            if tz is None:
                return value
            localize = getattr(tz, "localize", None)
            if callable(localize):
                return localize(value)
            return value.replace(tzinfo=tz)

    with mock.patch("schedule.datetime.datetime", MockedDatetime):
        yield zone


@pytest.fixture(autouse=True)
def clean_scheduler():
    schedule.clear()
    yield
    schedule.clear()


def test_daily_schedule_accepts_timezone_name():
    with fixed_now(2024, 1, 1, 10, 0):
        job = schedule.every().day.at("10:30", "UTC").do(mock.Mock())

        assert job.at_time == datetime.time(10, 30)
        assert job.at_time_zone is not None
        assert job.next_run is not None
        assert job.next_run.tzinfo is not None
        assert job.next_run.date() == datetime.date(2024, 1, 2)
        assert (job.next_run.hour, job.next_run.minute) == (10, 30)


def test_invalid_timezone_name_is_rejected():
    with pytest.raises(ScheduleValueError):
        schedule.every().day.at("10:30", "Not/A_Real_Zone")


def test_weekday_specific_time_schedules_next_occurrence():
    calls = mock.Mock()
    with fixed_now(2010, 1, 6, 13, 16):  # Wednesday
        job = schedule.every().wednesday.at("14:12").do(calls)
        assert job.next_run == datetime.datetime(2010, 1, 6, 14, 12)
        schedule.run_pending()
        assert calls.call_count == 0

    with fixed_now(2010, 1, 6, 14, 16):
        schedule.run_pending()
        assert calls.call_count == 1


def test_tags_filter_and_clear():
    first = schedule.every().second.do(mock.Mock()).tag("first", "shared")
    second = schedule.every().second.do(mock.Mock()).tag("second", "shared")
    third = schedule.every().second.do(mock.Mock()).tag("third")

    assert schedule.get_jobs() == [first, second, third]
    assert schedule.get_jobs("shared") == [first, second]
    assert schedule.get_jobs("missing") == []

    schedule.clear("shared")
    assert schedule.jobs == [third]
    assert schedule.get_jobs("third") == [third]


def test_time_range_stays_inside_inclusive_bounds():
    with fixed_now(2014, 6, 28, 12, 0):
        minutes = {
            schedule.every(5)
            .to(30)
            .minutes.do(mock.Mock())
            .next_run.minute
            for _ in range(100)
        }

    assert len(minutes) > 1
    assert min(minutes) >= 5
    assert max(minutes) <= 30


def test_weekly_schedule_preserves_wall_time_across_dst_transitions():
    with fixed_now_in_zone(2024, 3, 4, 11, 0, "America/New_York") as zone:
        spring_job = (
            schedule.every()
            .monday.at("10:00", "America/New_York")
            .do(mock.Mock())
        )

    spring_expected = zone.localize(datetime.datetime(2024, 3, 11, 10, 0))
    assert spring_job.next_run == spring_expected
    assert spring_job.next_run.utcoffset() == datetime.timedelta(hours=-4)

    with fixed_now_in_zone(2024, 10, 28, 11, 0, "America/New_York") as zone:
        fall_job = (
            schedule.every()
            .monday.at("10:00", "America/New_York")
            .do(mock.Mock())
        )

    fall_expected = zone.localize(datetime.datetime(2024, 11, 4, 10, 0))
    assert fall_job.next_run == fall_expected
    assert fall_job.next_run.utcoffset() == datetime.timedelta(hours=-5)


def test_daily_schedule_preserves_wall_time_across_dst_transitions():
    with fixed_now_in_zone(2024, 3, 9, 10, 0, "America/New_York") as zone:
        spring_job = (
            schedule.every().day.at("10:00", "America/New_York").do(mock.Mock())
        )

    spring_expected = zone.localize(datetime.datetime(2024, 3, 10, 10, 0))
    assert spring_job.next_run == spring_expected
    assert spring_job.next_run.utcoffset() == datetime.timedelta(hours=-4)

    with fixed_now_in_zone(2024, 11, 2, 10, 0, "America/New_York") as zone:
        fall_job = (
            schedule.every().day.at("10:00", "America/New_York").do(mock.Mock())
        )

    fall_expected = zone.localize(datetime.datetime(2024, 11, 3, 10, 0))
    assert fall_job.next_run == fall_expected
    assert fall_job.next_run.utcoffset() == datetime.timedelta(hours=-5)


def test_deadline_removes_job_after_last_run():
    calls = mock.Mock()
    with fixed_now(2020, 1, 1, 11, 35, 10):
        schedule.every(5).seconds.until("11:35:20").do(calls)

    with fixed_now(2020, 1, 1, 11, 35, 15):
        schedule.run_pending()
        assert calls.call_count == 1
        assert len(schedule.jobs) == 1

    with fixed_now(2020, 1, 1, 11, 35, 20):
        schedule.run_all()
        assert calls.call_count == 2
        assert len(schedule.jobs) == 0


def test_exception_propagates_and_keeps_registry_intact():
    def failing_job():
        raise RuntimeError("boom")

    job = schedule.every().second.do(failing_job)
    with pytest.raises(RuntimeError, match="boom"):
        schedule.run_all()
    assert schedule.jobs == [job]


def test_decorator_arguments_are_forwarded():
    calls = mock.Mock()

    @repeat(schedule.every().minute, 1, 2, "three", foo=23, bar={})
    def decorated(*args, **kwargs):
        calls(*args, **kwargs)

    schedule.run_all()
    calls.assert_called_once_with(1, 2, "three", foo=23, bar={})
