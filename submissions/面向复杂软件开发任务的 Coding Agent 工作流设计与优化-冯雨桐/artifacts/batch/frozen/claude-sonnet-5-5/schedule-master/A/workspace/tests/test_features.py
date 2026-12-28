import datetime

import pytest

import schedule
from schedule import ScheduleError, ScheduleValueError, Scheduler, every, repeat

from conftest import make_mock_job, mock_datetime

real_datetime = datetime.datetime


# ---- exception handling ------------------------------------------------


def test_invalid_time_formats_raise_schedule_value_error():
    for bad in ("25:00", "10:61", "10:30:61", "1030", "", "a:b"):
        with pytest.raises(ScheduleValueError):
            every().day.at(bad)


def test_at_on_unsupported_unit_raises():
    with pytest.raises(ScheduleValueError):
        every().second.at("10:30")
    with pytest.raises(ScheduleValueError):
        every().week.at("10:30")


def test_job_exception_propagates_and_job_stays_scheduled():
    def boom():
        raise RuntimeError("boom")

    every().second.do(boom)
    with pytest.raises(RuntimeError):
        schedule.run_all()
    assert len(schedule.jobs) == 1


def test_failing_job_does_not_block_other_scheduler():
    sched_a, sched_b = Scheduler(), Scheduler()
    ok = make_mock_job()

    def boom():
        raise ValueError("x")

    sched_a.every().second.do(boom)
    sched_b.every().second.do(ok)
    with pytest.raises(ValueError):
        sched_a.run_all()
    sched_b.run_all()
    assert ok.call_count == 1


# ---- several jobs at once ---------------------------------------------


def test_multiple_jobs_run_in_next_run_order():
    order = []
    with mock_datetime(2010, 1, 6, 12, 0):
        every(3).minutes.do(lambda: order.append("three"))
        every(1).minutes.do(lambda: order.append("one"))
        every(2).minutes.do(lambda: order.append("two"))
    with mock_datetime(2010, 1, 6, 12, 10):
        schedule.run_pending()
    assert order == ["one", "two", "three"]


def test_multiple_jobs_only_due_ones_run():
    fast, slow = make_mock_job("fast"), make_mock_job("slow")
    with mock_datetime(2010, 1, 6, 12, 0):
        every(1).minutes.do(fast)
        every(1).hours.do(slow)
    with mock_datetime(2010, 1, 6, 12, 5):
        schedule.run_pending()
    assert fast.call_count == 1
    assert slow.call_count == 0


def test_independent_schedulers_do_not_share_jobs():
    a, b = Scheduler(), Scheduler()
    a.every().second.do(make_mock_job())
    a.every().second.do(make_mock_job())
    b.every().second.do(make_mock_job())
    assert len(a.jobs) == 2
    assert len(b.jobs) == 1
    assert schedule.jobs == []
    a.clear()
    assert len(a.jobs) == 0
    assert len(b.jobs) == 1


def test_scheduler_idle_seconds_and_next_run_with_no_jobs():
    sched = Scheduler()
    assert sched.next_run is None
    assert sched.idle_seconds is None
    assert sched.get_next_run("tag") is None


# ---- decorator ---------------------------------------------------------


def test_run_all_with_decorator():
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


def test_run_all_with_decorator_args():
    mock_job = make_mock_job()

    @repeat(every().minute, 1, 2, "three", foo=23, bar={})
    def job(*args, **kwargs):
        mock_job(*args, **kwargs)

    schedule.run_all()
    mock_job.assert_called_once_with(1, 2, "three", foo=23, bar={})


def test_run_all_with_decorator_defaultargs():
    mock_job = make_mock_job()

    @repeat(every().minute)
    def job(nothing=None):
        mock_job(nothing)

    schedule.run_all()
    mock_job.assert_called_once_with(None)


def test_decorator_returns_original_function():
    @repeat(every().minute)
    def job():
        return 42

    assert job() == 42
    assert len(schedule.jobs) == 1


# ---- time zones --------------------------------------------------------


pytz = pytest.importorskip("pytz")


def _local_utc_offset(moment):
    return moment.astimezone().utcoffset()


def test_at_with_timezone_name_is_converted_to_local_time():
    # Naive "now" is interpreted as the machine's local time, so compute the
    # expected result through the same conversion.
    with mock_datetime(2010, 1, 6, 12, 0) as now:
        job = every().day.at("23:00", "Asia/Tokyo").do(make_mock_job())
        tokyo = pytz.timezone("Asia/Tokyo")
        local_now = now.astimezone(tokyo)
        expected_tokyo = tokyo.localize(
            real_datetime(
                local_now.year, local_now.month, local_now.day, 23, 0, 0
            )
        )
        if expected_tokyo <= local_now:
            expected_tokyo += datetime.timedelta(days=1)
            expected_tokyo = tokyo.normalize(expected_tokyo)
        expected = expected_tokyo.astimezone().replace(tzinfo=None)
        assert job.next_run == expected


def test_different_timezones_give_different_next_runs():
    with mock_datetime(2010, 1, 6, 12, 0):
        tokyo = every().day.at("10:30", "Asia/Tokyo").do(make_mock_job())
        ny = every().day.at("10:30", "America/New_York").do(make_mock_job())
        assert tokyo.next_run != ny.next_run
        # Tokyo is 14 hours ahead of New York in January.
        diff = abs(tokyo.next_run - ny.next_run)
        assert diff in (
            datetime.timedelta(hours=14),
            datetime.timedelta(hours=10),
        )


def test_at_with_tzinfo_object():
    with mock_datetime(2010, 1, 6, 12, 0):
        job = every().day.at("10:30", pytz.utc).do(make_mock_job())
        assert job.at_time_zone is pytz.utc
        assert job.next_run is not None
        assert job.next_run.tzinfo is None


def test_timezone_job_runs_when_due():
    mock_job = make_mock_job()
    with mock_datetime(2010, 1, 6, 12, 0):
        job = every().day.at("10:30", "Europe/Amsterdam").do(mock_job)
        due = job.next_run
    with mock_datetime(due.year, due.month, due.day, due.hour, due.minute) as _:
        schedule.run_pending()
    assert mock_job.call_count == 1


def test_invalid_timezone_arguments():
    with pytest.raises(ScheduleValueError):
        every().day.at("10:30", "Not/AZone")
    with pytest.raises(TypeError):
        every().day.at("10:30", 5)
    with pytest.raises(ScheduleValueError):
        every().hour.at(":30", "Europe/Amsterdam")


def test_timezone_for_weekly_job():
    with mock_datetime(2010, 1, 6, 12, 0):
        job = every().monday.at("09:00", "Asia/Tokyo").do(make_mock_job())
        assert job.next_run is not None
        assert job.next_run > real_datetime(2010, 1, 6, 12, 0)
