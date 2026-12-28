import datetime as dt
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import schedule
from schedule import IntervalError, ScheduleError, ScheduleValueError, every, repeat


@pytest.fixture(autouse=True)
def clean_default_scheduler():
    schedule.clear()
    yield
    schedule.clear()


@pytest.fixture
def clock(monkeypatch):
    clock = SimpleNamespace(now=dt.datetime(2024, 1, 3, 10))  # Wednesday

    class FrozenDateTime(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            instant = clock.now
            if tz is not None:
                return instant.astimezone(tz)
            if instant.tzinfo is not None:
                return instant.astimezone().replace(tzinfo=None)
            return instant

    fake_datetime = SimpleNamespace(**vars(dt))
    fake_datetime.datetime = FrozenDateTime
    monkeypatch.setattr(schedule, "datetime", fake_datetime)
    return clock


@pytest.mark.parametrize(
    ("unit", "step"),
    [("seconds", 1), ("minutes", 60), ("hours", 3600), ("days", 86400),
     ("weeks", 7 * 86400)],
)
def test_periodic_units_skip_missed_runs(clock, unit, step):
    work = Mock()
    job = getattr(every(), unit).do(work)
    start = clock.now
    period = dt.timedelta(seconds=step)
    assert job.unit == unit
    assert job.last_run is None
    assert job.next_run == start + period
    assert not job.should_run
    schedule.run_pending()
    work.assert_not_called()

    clock.now = start + 3 * period
    assert job.should_run
    schedule.run_pending()
    work.assert_called_once_with()
    assert job.last_run == clock.now
    assert job.next_run == clock.now + period
    assert not job.should_run
    schedule.run_pending()
    work.assert_called_once_with()


@pytest.mark.parametrize("unit", ["second", "minute", "hour", "day", "week"])
def test_singular_unit_requires_one_interval(unit):
    with pytest.raises(IntervalError):
        getattr(every(2), unit)


@pytest.mark.parametrize(
    "weekday", ["monday", "tuesday", "wednesday", "thursday", "friday",
                "saturday", "sunday"],
)
def test_weekdays_are_weekly_and_require_one_interval(weekday):
    job = getattr(every(), weekday)
    assert job.unit == "weeks"
    assert job.start_day == weekday
    with pytest.raises(IntervalError, match=rf"Scheduling \.{weekday}\(\)"):
        getattr(every(2), weekday)


@pytest.mark.parametrize(
    ("builder", "at_time", "expected"),
    [
        (lambda: every().day, "10:30", dt.datetime(2024, 1, 3, 10, 30)),
        (lambda: every().day, "10:00", dt.datetime(2024, 1, 4, 10)),
        (lambda: every(2).days, "10:30", dt.datetime(2024, 1, 5, 10, 30)),
        (lambda: every().wednesday, "14:12", dt.datetime(2024, 1, 3, 14, 12)),
        (lambda: every().wednesday, "09:59", dt.datetime(2024, 1, 10, 9, 59)),
        (lambda: every().monday, "10:30:01", dt.datetime(2024, 1, 8, 10, 30, 1)),
        (lambda: every().hour, ":15", dt.datetime(2024, 1, 3, 10, 15)),
        (lambda: every().hour, "15:25", dt.datetime(2024, 1, 3, 10, 15, 25)),
        (lambda: every().minute, ":15", dt.datetime(2024, 1, 3, 10, 0, 15)),
    ],
)
def test_calendar_jobs_run_at_expected_time(clock, builder, at_time, expected):
    work = Mock()
    job = builder().at(at_time).do(work)
    assert job.next_run == expected
    clock.now = expected - dt.timedelta(microseconds=1)
    schedule.run_pending()
    work.assert_not_called()
    clock.now = expected
    schedule.run_pending()
    work.assert_called_once_with()
    assert job.next_run > expected


def test_random_interval_is_inclusive_and_redrawn_after_execution(clock, monkeypatch):
    draw = Mock(side_effect=[5, 10, 7])
    monkeypatch.setattr(schedule.random, "randint", draw)
    work = Mock()
    job = every(5).to(10).minutes.do(work)
    assert job.next_run == clock.now + dt.timedelta(minutes=5)
    clock.now = job.next_run
    schedule.run_pending()
    assert job.next_run == clock.now + dt.timedelta(minutes=10)
    clock.now = job.next_run
    schedule.run_pending()
    assert job.next_run == clock.now + dt.timedelta(minutes=7)
    assert work.call_count == 2
    assert draw.call_args_list == [((5, 10), {})] * 3


def test_tags_filter_jobs_and_next_run_without_mutating_the_list(clock):
    weekly = every().week.do(Mock()).tag("weekly", "shared", "shared")
    daily = every().day.do(Mock()).tag("daily", "shared")
    hourly = every().hour.do(Mock()).tag("hourly")
    assert weekly.tags == {"weekly", "shared"}
    all_jobs = schedule.get_jobs()
    assert all_jobs == [weekly, daily, hourly]
    all_jobs.clear()
    assert schedule.jobs is schedule.default_scheduler.jobs
    assert schedule.get_jobs("shared") == [weekly, daily]
    assert schedule.get_jobs("unknown") == []
    assert schedule.next_run() == hourly.next_run
    assert schedule.next_run("shared") == daily.next_run
    assert schedule.next_run("unknown") is None
    schedule.clear("shared")
    assert schedule.jobs == [hourly]
    schedule.clear()
    assert schedule.jobs == []
    assert schedule.next_run() is None


def test_tags_are_unique_and_must_be_hashable():
    job = every().second.do(Mock()).tag(0, "a", True, "a")
    assert job.tags == {0, "a", True}
    for unhashable in ({}, [], ([],)):
        with pytest.raises(TypeError):
            job.tag("new", unhashable)
        assert job.tags == {0, "a", True}


def test_run_all_forwards_arguments_and_allows_cancellation(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr(schedule.time, "sleep", sleep)
    schedule.every().hour.do(lambda: schedule.CancelJob)
    schedule.every().day.do(lambda: schedule.CancelJob())
    work = Mock()
    remaining = every().minute.do(work, 1, "three", foo=23, bar={})
    schedule.run_all(delay_seconds=0.5)
    work.assert_called_once_with(1, "three", foo=23, bar={})
    assert sleep.call_args_list == [((0.5,), {})] * 3
    schedule.cancel_job("missing")
    assert schedule.jobs == [remaining]
    schedule.cancel_job(remaining)
    schedule.cancel_job(remaining)
    assert schedule.jobs == []


def test_multiple_due_jobs_run_in_order_and_schedulers_are_independent(clock):
    results = []
    every(5).minutes.do(results.append, "last")
    first = every().minute.do(results.append, "first")
    every().minute.do(results.append, "second")
    another = schedule.Scheduler()
    another.every().minute.do(results.append, "independent")
    assert schedule.default_scheduler.next_run == first.next_run
    assert schedule.idle_seconds() == 60
    clock.now += dt.timedelta(minutes=6)
    assert schedule.idle_seconds() == -300
    schedule.run_pending()
    assert results == ["first", "second", "last"]
    another.run_pending()
    assert results[-1] == "independent"
    schedule.clear()
    assert len(another.jobs) == 1
    assert schedule.default_scheduler.next_run is None
    assert schedule.idle_seconds() is None


def test_successful_job_reschedules_from_its_completion(clock):
    def work():
        clock.now += dt.timedelta(seconds=10)
        return "done"

    job = every().minute.do(work)
    assert job.run() == "done"
    assert job.last_run == clock.now == dt.datetime(2024, 1, 3, 10, 0, 10)
    assert job.next_run == dt.datetime(2024, 1, 3, 10, 1, 10)


@pytest.mark.parametrize("runner", [schedule.run_pending, schedule.run_all])
def test_callback_exception_propagates_without_updating_job(clock, runner):
    error = RuntimeError("task failed")
    job = every().second.do(Mock(side_effect=error))
    first_run = job.next_run
    clock.now = first_run
    with pytest.raises(RuntimeError) as caught:
        runner()
    assert caught.value is error
    assert job.last_run is None
    assert job.next_run == first_run
    assert schedule.jobs == [job]


@pytest.mark.parametrize("text", ["25:00:00", "00:61:00", "00:00:61", "0:0:0", "x"])
def test_invalid_times_raise_schedule_value_error(text):
    with pytest.raises(ScheduleValueError):
        every().day.at(text)


def test_invalid_job_settings_cannot_register():
    with pytest.raises(TypeError):
        every().day.at(1030)
    with pytest.raises(ScheduleValueError):
        every().second.at("00:10")
    with pytest.raises(ScheduleValueError):
        every().week.at("10:30")
    with pytest.raises(ScheduleValueError):
        every().do(Mock())
    with pytest.raises(IntervalError):
        every(0).seconds.do(Mock())
    with pytest.raises(ScheduleError):
        every(5).to(4).minutes.do(Mock())
    job = every().day
    job.start_day = "monday"
    with pytest.raises(ScheduleValueError):
        job.do(Mock())
    job.unit, job.start_day = "weeks", "invalid"
    with pytest.raises(ScheduleValueError):
        job.do(Mock())
    with pytest.raises(ScheduleError):
        schedule.Job(1).day.do(Mock())
    assert schedule.jobs == []


@pytest.mark.parametrize(
    ("deadline", "expected"),
    [
        (dt.datetime(2030, 1, 2, 20, 30, 50), dt.datetime(2030, 1, 2, 20, 30, 50)),
        (dt.time(13, 30), dt.datetime(2024, 1, 3, 13, 30)),
        (dt.time(13, 30, 50), dt.datetime(2024, 1, 3, 13, 30, 50)),
        (dt.timedelta(days=40, hours=5), dt.datetime(2024, 2, 12, 15)),
        ("10:30", dt.datetime(2024, 1, 3, 10, 30)),
        ("10:30:50", dt.datetime(2024, 1, 3, 10, 30, 50)),
        ("2030-01-01", dt.datetime(2030, 1, 1)),
        ("2030-01-01 10:30", dt.datetime(2030, 1, 1, 10, 30)),
        ("2030-01-01 10:30:50", dt.datetime(2030, 1, 1, 10, 30, 50)),
    ],
)
def test_deadline_formats(clock, deadline, expected):
    assert every().day.until(deadline).do(Mock()).cancel_after == expected


@pytest.mark.parametrize(
    ("deadline", "error"),
    [(123, TypeError), ("123", ScheduleValueError), ("01-01-3000", ScheduleValueError),
     (dt.timedelta(seconds=-1), ScheduleValueError), ("09:59", ScheduleValueError)],
)
def test_invalid_deadlines(clock, deadline, error):
    with pytest.raises(error):
        every().day.until(deadline)


def test_job_deadline_is_inclusive_then_cancels_job(clock):
    work = Mock()
    every(5).seconds.until("10:00:10").do(work)
    clock.now += dt.timedelta(seconds=5)
    schedule.run_pending()
    work.assert_called_once_with()
    assert len(schedule.jobs) == 1
    clock.now += dt.timedelta(seconds=5)
    schedule.run_all()
    assert work.call_count == 2
    assert schedule.jobs == []


def test_expired_job_is_removed_without_running(clock):
    work = Mock()
    every(5).seconds.until(dt.timedelta(seconds=10)).do(work)
    clock.now += dt.timedelta(seconds=12)
    schedule.run_pending()
    work.assert_not_called()
    assert schedule.jobs == []


def test_repeat_preserves_callable_and_passes_arguments():
    work = Mock()
    decorator = repeat(every().minute, 1, "three", foo=23)

    def task(*args, **kwargs):
        work(*args, **kwargs)

    assert decorator(task) is task

    @repeat(every().hour)
    def with_default(message="default"):
        work(message)

    @repeat(every().day.at("11:00"))
    def daily():
        work("daily")

    schedule.run_all()
    assert work.call_args_list == [
        ((1, "three"), {"foo": 23}), (("default",), {}), (("daily",), {}),
    ]


def local_time(utc_time):
    return utc_time.replace(tzinfo=dt.timezone.utc).astimezone().replace(tzinfo=None)


def test_jobs_at_same_wall_time_in_different_zones(clock):
    pytz = pytest.importorskip("pytz")
    clock.now = dt.datetime(2024, 1, 3, 8, tzinfo=dt.timezone.utc)
    work = Mock()
    london = every().day.at("10:30", "Europe/London").do(work, "London")
    new_york_zone = pytz.timezone("America/New_York")
    new_york = every().day.at("10:30", new_york_zone).do(work, "New York")
    assert london.next_run == local_time(dt.datetime(2024, 1, 3, 10, 30))
    assert new_york.next_run == local_time(dt.datetime(2024, 1, 3, 15, 30))
    assert new_york.at_time_zone == new_york_zone
    clock.now = clock.now.replace(hour=10, minute=30)
    schedule.run_pending()
    work.assert_called_once_with("London")
    clock.now = clock.now.replace(hour=15)
    schedule.run_pending()
    assert work.call_args_list == [(('London',), {}), (('New York',), {})]


@pytest.mark.parametrize(
    ("start", "at_time", "first", "second"),
    [
        (dt.datetime(2024, 3, 10, 5), "02:30", dt.datetime(2024, 3, 10, 7, 30),
         dt.datetime(2024, 3, 11, 6, 30)),
        (dt.datetime(2024, 11, 3, 4), "01:30", dt.datetime(2024, 11, 3, 5, 30),
         dt.datetime(2024, 11, 4, 6, 30)),
    ],
)
def test_named_zones_handle_daylight_saving(clock, start, at_time, first, second):
    pytest.importorskip("pytz")
    clock.now = start.replace(tzinfo=dt.timezone.utc)
    work = Mock()
    job = every().day.at(at_time, "America/New_York").do(work)
    assert job.next_run == local_time(first)
    clock.now = first.replace(tzinfo=dt.timezone.utc)
    schedule.run_pending()
    work.assert_called_once_with()
    assert job.next_run == local_time(second)


def test_named_timezone_uses_local_zoneinfo_data_if_pytz_is_absent(clock, monkeypatch):
    zoneinfo = pytest.importorskip("zoneinfo")
    try:
        zoneinfo.ZoneInfo("UTC")
    except zoneinfo.ZoneInfoNotFoundError:
        pytest.skip("Local IANA time zone data is unavailable")
    monkeypatch.setitem(sys.modules, "pytz", None)
    clock.now = dt.datetime(2024, 1, 3, 8, tzinfo=dt.timezone.utc)
    job = every().day.at("10:30", "UTC").do(Mock())
    assert job.next_run == local_time(dt.datetime(2024, 1, 3, 10, 30))
    with pytest.raises(ScheduleValueError):
        every().day.at("10:30", "Invalid/Zone")


def test_fixed_offset_timezone_and_validation(clock):
    clock.now = dt.datetime(2024, 1, 3, 8, tzinfo=dt.timezone.utc)
    offset = dt.timezone(dt.timedelta(hours=5, minutes=30))
    job = every().day.at("14:15", offset).do(Mock())
    assert job.next_run == local_time(dt.datetime(2024, 1, 3, 8, 45))
    with pytest.raises(TypeError):
        every().day.at("14:15", 5)
