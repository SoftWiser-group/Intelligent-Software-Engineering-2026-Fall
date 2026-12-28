from __future__ import annotations

import datetime
from contextlib import contextmanager
from unittest import mock

import pytest

import schedule
from schedule import IntervalError, ScheduleValueError, repeat


@contextmanager
def fixed_now(year, month, day, hour, minute, second=0):
    class MockedDatetime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(year, month, day, hour, minute, second)
            return value.replace(tzinfo=tz) if tz is not None else value

    with mock.patch("schedule.datetime.datetime", MockedDatetime):
        yield


@pytest.fixture(autouse=True)
def clean_scheduler():
    schedule.clear()
    yield
    schedule.clear()


def test_unified_api_and_units():
    assert schedule.__version__
    assert schedule.every().seconds.unit == "seconds"
    assert schedule.every().minutes.unit == "minutes"
    assert schedule.every().hours.unit == "hours"
    assert schedule.every().days.unit == "days"
    assert schedule.every().weeks.unit == "weeks"

    job = schedule.Job(2)
    with pytest.raises(IntervalError):
        job.minute
    with pytest.raises(IntervalError):
        job.monday


def test_execution_arguments_and_cancellation():
    calls = mock.Mock()
    schedule.every().second.do(calls, 1, 2, "three", foo=23, bar={})
    schedule.run_all()
    calls.assert_called_once_with(1, 2, "three", foo=23, bar={})

    def stop():
        return schedule.CancelJob

    schedule.clear()
    schedule.every().second.do(stop)
    kept = schedule.every().second.do(mock.Mock())
    assert len(schedule.jobs) == 2
    schedule.run_all()
    assert schedule.jobs == [kept]
    schedule.cancel_job("Not a job")
    schedule.cancel_job(kept)
    assert schedule.jobs == []


def test_next_run_and_repeat_defaults():
    calls = mock.Mock()

    with fixed_now(2010, 1, 6, 13, 16):
        schedule.every().day.do(mock.Mock())
        schedule.every().hour.do(mock.Mock())
        assert schedule.next_run() == datetime.datetime(2010, 1, 6, 14, 16)

        schedule.clear()

        @repeat(schedule.every().minute)
        def decorated(nothing=None):
            calls(nothing)

        schedule.run_all()
    calls.assert_called_once_with(None)


def test_at_validation():
    with pytest.raises(ScheduleValueError):
        schedule.every().day.at("25:00:00")
    with pytest.raises(ScheduleValueError):
        schedule.every().day.at("1:0:0")
