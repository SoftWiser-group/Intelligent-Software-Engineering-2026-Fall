import datetime

import pytest

import schedule
from schedule import (
    CancelJob,
    IntervalError,
    ScheduleError,
    ScheduleValueError,
    Scheduler,
    every,
    repeat,
)

from conftest import make_mock_job, mock_datetime

real_datetime = datetime.datetime


def test_public_api_and_version():
    assert isinstance(schedule.__version__, str)
    for name in ("every", "repeat", "run_pending", "run_all", "clear", "get_jobs"):
        assert callable(getattr(schedule, name))
    assert issubclass(IntervalError, ScheduleValueError)
    assert issubclass(ScheduleValueError, ScheduleError)
    assert issubclass(ScheduleError, Exception)


# ---- basic scheduling -------------------------------------------------


def test_time_units():
    assert every().seconds.unit == "seconds"
    assert every().minutes.unit == "minutes"
    assert every().hours.unit == "hours"
    assert every().days.unit == "days"
    assert every().weeks.unit == "weeks"


def test_singular_units_require_interval_one():
    job = schedule.Job(interval=2)
    for attr in ("minute", "hour", "day", "week"):
        with pytest.raises(IntervalError):
            getattr(job, attr)
    for day in (
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    ):
        with pytest.raises(
            IntervalError,
            match=(
                r"Scheduling \.%s\(\) jobs is only allowed for weekly jobs\. "
                r"Using \.%s\(\) on a job scheduled to run every 2 or more "
                r"weeks is not supported\." % (day, day)
            ),
        ):
            getattr(job, day)


def test_invalid_job_configuration():
    job = schedule.Job(interval=2)
    job.unit = "foo"
    with pytest.raises(ScheduleValueError):
        job.at("1:0:0")
    with pytest.raises(ScheduleValueError):
        job._schedule_next_run()

    job.unit = "days"
    job.start_day = 1
    with pytest.raises(ScheduleValueError):
        job._schedule_next_run()

    job.unit = "weeks"
    job.start_day = "bar"
    with pytest.raises(ScheduleValueError):
        job._schedule_next_run()

    job.unit = "days"
    for bad in ("25:00:00", "00:61:00", "00:00:61", "25:0:0", "0:61:0", "0:0:61"):
        with pytest.raises(ScheduleValueError):
            job.at(bad)

    job.latest = 1
    with pytest.raises(ScheduleError):
        job._schedule_next_run()
    job.latest = 3
    with pytest.raises(ScheduleError):
        job._schedule_next_run()


def test_latest_smaller_than_interval():
    job = every(5).to(3).minutes
    with pytest.raises(ScheduleError):
        job.do(make_mock_job())


@pytest.mark.parametrize(
    "unit,delta",
    [
        ("second", datetime.timedelta(seconds=1)),
        ("minute", datetime.timedelta(minutes=1)),
        ("hour", datetime.timedelta(hours=1)),
        ("day", datetime.timedelta(days=1)),
        ("week", datetime.timedelta(weeks=1)),
    ],
)
def test_run_every_unit(unit, delta):
    mock_job = make_mock_job()
    with mock_datetime(2010, 1, 6, 12, 0, 0) as now:
        job = getattr(every(), unit).do(mock_job)
        assert job.next_run == now + delta
        schedule.run_pending()
        assert mock_job.call_count == 0
    with mock_datetime(2010, 1, 6, 12, 0, 0) as now:
        pass
    later = now + delta
    with mock_datetime(
        later.year, later.month, later.day, later.hour, later.minute, later.second
    ):
        schedule.run_pending()
        assert mock_job.call_count == 1


def test_run_every_n_minutes_and_hours():
    mock_job = make_mock_job()
    with mock_datetime(2010, 1, 6, 12, 0):
        every(5).minutes.do(mock_job)
        every(2).hours.do(mock_job)
    with mock_datetime(2010, 1, 6, 12, 4):
        schedule.run_pending()
        assert mock_job.call_count == 0
    with mock_datetime(2010, 1, 6, 12, 5):
        schedule.run_pending()
        assert mock_job.call_count == 1
    with mock_datetime(2010, 1, 6, 14, 0):
        schedule.run_pending()
        assert mock_job.call_count == 3


def test_run_pending_does_not_run_missed_jobs_repeatedly():
    mock_job = make_mock_job()
    with mock_datetime(2010, 1, 6, 12, 0):
        every().minute.do(mock_job)
    with mock_datetime(2010, 1, 6, 13, 0):
        schedule.run_pending()
        assert mock_job.call_count == 1


def test_job_func_args_are_passed_on():
    mock_job = make_mock_job()
    every().second.do(mock_job, 1, 2, "three", foo=23, bar={})
    schedule.run_all()
    mock_job.assert_called_once_with(1, 2, "three", foo=23, bar={})


def test_do_without_scheduler_raises():
    with pytest.raises(ScheduleError):
        schedule.Job(1).seconds.do(make_mock_job())


def test_run_all_delay_between_jobs():
    from unittest import mock

    sched = Scheduler()
    sched.every().second.do(make_mock_job())
    sched.every().second.do(make_mock_job())
    with mock.patch("schedule.time.sleep") as sleep:
        sched.run_all(delay_seconds=3)
    assert sleep.call_count == 2
    sleep.assert_called_with(3)


# ---- specific time points ---------------------------------------------


def test_at_time_daily():
    mock_job = make_mock_job()
    with mock_datetime(2010, 1, 6, 9, 0):
        every().day.at("10:30").do(mock_job)
        schedule.run_pending()
        assert mock_job.call_count == 0
    with mock_datetime(2010, 1, 6, 10, 29):
        schedule.run_pending()
        assert mock_job.call_count == 0
    with mock_datetime(2010, 1, 6, 10, 31):
        schedule.run_pending()
        assert mock_job.call_count == 1
        assert schedule.next_run() == real_datetime(2010, 1, 7, 10, 30)


def test_at_time_already_passed_today_runs_tomorrow():
    with mock_datetime(2010, 1, 6, 12, 0):
        job = every().day.at("10:30").do(make_mock_job())
        assert job.next_run == real_datetime(2010, 1, 7, 10, 30)


def test_at_time_with_seconds():
    with mock_datetime(2010, 1, 6, 12, 0):
        job = every().day.at("12:00:30").do(make_mock_job())
        assert job.next_run == real_datetime(2010, 1, 6, 12, 0, 30)


def test_at_hourly_and_minutely():
    with mock_datetime(2010, 1, 6, 12, 20, 10):
        assert every().hour.at(":30").do(make_mock_job()).next_run == real_datetime(
            2010, 1, 6, 12, 30, 0
        )
        assert every().hour.at(":10").do(make_mock_job()).next_run == real_datetime(
            2010, 1, 6, 13, 10, 0
        )
        assert every().minute.at(":30").do(make_mock_job()).next_run == real_datetime(
            2010, 1, 6, 12, 20, 30
        )
        assert every().minute.at(":05").do(make_mock_job()).next_run == real_datetime(
            2010, 1, 6, 12, 21, 5
        )


def test_at_rejects_bad_input():
    with pytest.raises(ScheduleValueError):
        every().day.at("10")
    with pytest.raises(ScheduleValueError):
        every().day.at("ab:cd")
    with pytest.raises(ScheduleValueError):
        every().hour.at("10:30:00:00")
    with pytest.raises(ScheduleValueError):
        every().minute.at("30")
    with pytest.raises(ScheduleValueError):
        every().second.at(":10")
    with pytest.raises(TypeError):
        every().day.at(1030)


def test_run_every_n_days_at_specific_time():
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


def test_run_every_weekday_at_specific_time_today():
    mock_job = make_mock_job()
    with mock_datetime(2010, 1, 6, 13, 16):  # Wednesday
        every().wednesday.at("14:12").do(mock_job)
        schedule.run_pending()
        assert mock_job.call_count == 0
    with mock_datetime(2010, 1, 6, 14, 16):
        schedule.run_pending()
        assert mock_job.call_count == 1


def test_run_every_weekday_at_specific_time_past_today():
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


def test_weekday_without_time():
    with mock_datetime(2010, 1, 6, 13, 16):  # Wednesday
        assert every().friday.do(make_mock_job()).next_run == real_datetime(
            2010, 1, 8, 13, 16
        )
        assert every().wednesday.do(make_mock_job()).next_run == real_datetime(
            2010, 1, 13, 13, 16
        )
        assert every().monday.do(make_mock_job()).next_run == real_datetime(
            2010, 1, 11, 13, 16
        )


# ---- time ranges -------------------------------------------------------


def test_time_range():
    with mock_datetime(2014, 6, 28, 12, 0):
        mock_job = make_mock_job()
        minutes = set(
            every(5).to(30).minutes.do(mock_job).next_run.minute for _ in range(100)
        )
        assert len(minutes) > 1
        assert min(minutes) >= 5
        assert max(minutes) <= 30


def test_time_range_repr_mentions_latest():
    job = every(5).to(10).minutes.do(make_mock_job())
    assert "Every 5 to 10 minutes" in repr(job)


# ---- tags, get_jobs, clear --------------------------------------------


def test_tag_type_enforcement():
    job1 = every().second.do(make_mock_job(name="job1"))
    with pytest.raises(TypeError):
        job1.tag({})
    with pytest.raises(TypeError):
        job1.tag(1, "a", [])
    job1.tag(0, "a", True)
    assert len(job1.tags) == 3


def test_get_by_tag():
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

    assert schedule.get_jobs("tag5") == []
    schedule.clear()
    assert len(schedule.jobs) == 0


def test_get_jobs_returns_copy():
    every().second.do(make_mock_job())
    snapshot = schedule.get_jobs()
    snapshot.clear()
    assert len(schedule.jobs) == 1


def test_clear_by_tag():
    every().second.do(make_mock_job(name="job1")).tag("tag1")
    every().second.do(make_mock_job(name="job2")).tag("tag1", "tag2")
    every().second.do(make_mock_job(name="job3")).tag("tag3", "tag3", "tag3", "tag2")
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


# ---- cancellation ------------------------------------------------------


def test_cancel_job():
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


def test_cancel_jobs():
    def stop_job():
        return schedule.CancelJob

    every().second.do(stop_job)
    every().second.do(stop_job)
    every().second.do(stop_job)
    assert len(schedule.jobs) == 3
    schedule.run_all()
    assert len(schedule.jobs) == 0


def test_cancel_job_returning_cancel_job_instance():
    sched = Scheduler()
    sched.every().second.do(lambda: CancelJob())
    sched.run_all()
    assert sched.jobs == []


# ---- status tracking ---------------------------------------------------


def test_next_run_property():
    with mock_datetime(2010, 1, 6, 13, 16):
        every().day.do(make_mock_job("daily"))
        every().hour.do(make_mock_job("hourly"))
        assert len(schedule.jobs) == 2
        assert schedule.next_run() == real_datetime(2010, 1, 6, 14, 16)


def test_next_run_with_tag():
    with mock_datetime(2010, 1, 6, 13, 16):
        every().day.do(make_mock_job()).tag("daily")
        every().hour.do(make_mock_job()).tag("hourly")
        assert schedule.next_run("daily") == real_datetime(2010, 1, 7, 13, 16)
        assert schedule.next_run("missing") is None


def test_idle_seconds():
    assert schedule.default_scheduler.next_run is None
    assert schedule.idle_seconds() is None

    mock_job = make_mock_job()
    with mock_datetime(2020, 12, 9, 21, 46):
        job = every().hour.do(mock_job)
        assert schedule.idle_seconds() == 60 * 60
        schedule.cancel_job(job)
        assert schedule.next_run() is None
        assert schedule.idle_seconds() is None


def test_last_run_and_next_run_update_after_run():
    mock_job = make_mock_job()
    with mock_datetime(2010, 1, 6, 12, 0):
        job = every(10).minutes.do(mock_job)
        assert job.last_run is None
    with mock_datetime(2010, 1, 6, 12, 10):
        schedule.run_pending()
        assert job.last_run == real_datetime(2010, 1, 6, 12, 10)
        assert job.next_run == real_datetime(2010, 1, 6, 12, 20)


def test_str_and_repr():
    def my_job(x, y=1):
        pass

    job = every().day.at("10:30").do(my_job, 5, y=2)
    assert "my_job(5, y=2)" in repr(job)
    assert "at 10:30:00" in repr(job)
    assert "my_job" in str(job)
    assert "[never]" in repr(job)
    assert "[None]" in repr(schedule.Job(1))


# ---- until -------------------------------------------------------------


def test_until_time():
    mock_job = make_mock_job()
    with mock_datetime(2020, 1, 1, 10, 0, 0) as m:
        assert every().day.until(real_datetime(3000, 1, 1, 20, 30)).do(
            mock_job
        ).cancel_after == real_datetime(3000, 1, 1, 20, 30, 0)
        assert every().day.until(datetime.time(12, 30)).do(
            mock_job
        ).cancel_after == m.replace(hour=12, minute=30, second=0, microsecond=0)
        assert every().day.until(
            datetime.timedelta(days=40, hours=5, minutes=12, seconds=42)
        ).do(mock_job).cancel_after == real_datetime(2020, 2, 10, 15, 12, 42)
        assert every().day.until("10:30").do(mock_job).cancel_after == m.replace(
            hour=10, minute=30, second=0, microsecond=0
        )
        assert every().day.until("10:30:50").do(mock_job).cancel_after == m.replace(
            hour=10, minute=30, second=50, microsecond=0
        )
        assert every().day.until("3000-01-01 10:30").do(
            mock_job
        ).cancel_after == real_datetime(3000, 1, 1, 10, 30, 0)
        assert every().day.until("3000-01-01 10:30:50").do(
            mock_job
        ).cancel_after == real_datetime(3000, 1, 1, 10, 30, 50)
        assert every().day.until("3000-01-01").do(mock_job).cancel_after == (
            real_datetime(3000, 1, 1)
        )

    with pytest.raises(TypeError):
        every().day.until(123)
    with pytest.raises(ScheduleValueError):
        every().day.until("123")
    with pytest.raises(ScheduleValueError):
        every().day.until("01-01-3000")
    with pytest.raises(ScheduleValueError):
        every().day.until(real_datetime(2019, 12, 31, 23, 59))
    with pytest.raises(ScheduleValueError):
        every().day.until(datetime.timedelta(minutes=-1))
    one_hour_ago = real_datetime.now() - datetime.timedelta(hours=1)
    with pytest.raises(ScheduleValueError):
        every().day.until(one_hour_ago)


def test_until_unschedules_after_deadline_passes():
    mock_job = make_mock_job()
    with mock_datetime(2020, 1, 1, 11, 35, 10):
        every(5).seconds.until(datetime.time(11, 35, 20)).do(mock_job)
        with mock_datetime(2020, 1, 1, 11, 35, 15):
            schedule.run_pending()
            assert mock_job.call_count == 1
            assert len(schedule.jobs) == 1
        with mock_datetime(2020, 1, 1, 11, 35, 20):
            schedule.run_all()
            assert mock_job.call_count == 2
            assert len(schedule.jobs) == 0


def test_until_unschedules_when_run_is_past_deadline():
    mock_job = make_mock_job()
    with mock_datetime(2020, 1, 1, 11, 35, 10):
        every(5).seconds.until(datetime.time(11, 35, 20)).do(mock_job)
        with mock_datetime(2020, 1, 1, 11, 35, 50):
            schedule.run_pending()
            assert mock_job.call_count == 0
            assert len(schedule.jobs) == 0
