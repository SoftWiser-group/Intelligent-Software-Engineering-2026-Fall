"""Behavioral tests through the public scheduling API."""
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import Mock

import pytest
import pytz

import schedule
from schedule import IntervalError, ScheduleError, ScheduleValueError, every, repeat


@pytest.fixture(autouse=True)
def clean_jobs():
    schedule.clear()
    yield
    schedule.clear()


@pytest.fixture
def clock(monkeypatch):
    """Move wall time directly while preserving local/aware now() semantics."""
    class Clock(dt.datetime):
        instant = None

        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(cls.instant.timestamp(), tz)

    Clock.instant = Clock(2024, 1, 3, 10)  # Wednesday
    monkeypatch.setattr(dt, 'datetime', Clock)
    return Clock


@pytest.mark.parametrize('unit', ['seconds', 'minutes', 'hours', 'days', 'weeks'])
def test_fixed_interval_and_missed_polls(clock, unit):
    call = Mock()
    job = getattr(every(2), unit).do(call)
    period = dt.timedelta(**{unit: 2})
    assert job.next_run == clock.instant + period
    assert job.last_run is None
    assert not job.should_run
    schedule.run_pending()
    call.assert_not_called()
    clock.instant += 4 * period
    assert job.should_run
    schedule.run_pending()
    assert job.last_run == clock.instant
    assert job.next_run == clock.instant + period
    schedule.run_pending()
    call.assert_called_once_with()


@pytest.mark.parametrize('unit', ['second', 'minute', 'hour', 'day', 'week'])
def test_singular_units(unit):
    assert getattr(every(), unit).unit == unit + 's'
    with pytest.raises(IntervalError):
        getattr(every(2), unit)


@pytest.mark.parametrize('day,offset', [
    ('monday', 5), ('tuesday', 6), ('wednesday', 0), ('thursday', 1),
    ('friday', 2), ('saturday', 3), ('sunday', 4),
])
def test_weekday(clock, day, offset):
    with pytest.raises(IntervalError, match=f'only allowed for weekly jobs'):
        getattr(every(2), day)
    call = Mock()
    job = getattr(every(), day).at('14:12').do(call)
    due = clock.instant.replace(hour=14, minute=12) + dt.timedelta(days=offset)
    assert job.next_run == due
    clock.instant = due - dt.timedelta(seconds=1)
    schedule.run_pending()
    call.assert_not_called()
    clock.instant = due
    schedule.run_pending()
    call.assert_called_once_with()
    assert job.next_run == due + dt.timedelta(days=7)


@pytest.mark.parametrize('interval,unit,at,expected', [
    (1, 'day', '10:30', (3, 10, 30, 0)), (1, 'day', '08:15:02', (4, 8, 15, 2)),
    (2, 'days', '11:30', (5, 11, 30, 0)), (1, 'hour', ':05', (3, 10, 5, 0)),
    (1, 'minute', ':40', (3, 10, 0, 40)), (1, 'hour', '05:15', (3, 10, 5, 15)),
    (1, 'wednesday', '09:59', (10, 9, 59, 0)),
])
def test_clock_alignment(clock, interval, unit, at, expected):
    job = getattr(every(interval), unit).at(at).do(Mock())
    assert job.next_run == clock(2024, 1, *expected)


def test_random_interval_resampled(clock, monkeypatch):
    choose = Mock(side_effect=[5, 10, 7])
    monkeypatch.setattr('random.randint', choose)
    job = every(5).to(10).minutes.do(Mock())
    for minutes in (5, 10, 7):
        choose.assert_called_with(5, 10)
        assert job.next_run == clock.instant + dt.timedelta(minutes=minutes)
        if minutes != 7:
            clock.instant = job.next_run
            schedule.run_pending()


def test_tags_clearing_and_cancellation():
    first = every().hour.do(Mock()).tag('daily', 'shared', 'daily')
    second = every().minute.do(Mock()).tag('shared', 0)
    third = every().day.do(Mock())
    with pytest.raises(TypeError):
        third.tag('partial', [])
    assert not third.tags
    assert first.tags == {'daily', 'shared'}
    assert schedule.get_jobs('shared') == [first, second]
    assert schedule.get_jobs(0) == [second]
    assert schedule.get_jobs('missing') == []
    schedule.get_jobs().clear()
    alias = schedule.jobs
    schedule.clear('daily')
    schedule.cancel_job(first)
    assert alias == [second, third]
    schedule.cancel_job(second)
    assert alias == [third]
    schedule.clear()
    assert alias == []


@pytest.mark.parametrize('signal', [schedule.CancelJob, schedule.CancelJob()])
def test_self_cancel_and_independent_scheduler(signal):
    other = schedule.Scheduler()
    call = Mock(return_value=signal)
    for _ in range(3):
        other.every().second.do(call, 1, 2, label='done')
    assert schedule.get_jobs() == []
    other.run_all()
    assert call.call_count == 3
    call.assert_called_with(1, 2, label='done')
    assert other.jobs == []


def test_deadline_queries_and_run_order(clock):
    calls = []
    slow = every().day.do(calls.append, 'day').tag('daily')
    fast = every().hour.do(calls.append, 'hour')
    assert schedule.next_run() == schedule.default_scheduler.next_run == fast.next_run
    assert schedule.next_run('daily') == slow.next_run
    assert schedule.next_run('missing') is None
    assert schedule.idle_seconds() == 3600
    clock.instant += dt.timedelta(days=1)
    schedule.run_pending()
    assert calls == ['hour', 'day']
    schedule.clear()
    assert schedule.next_run() is schedule.idle_seconds() is None


@pytest.mark.parametrize('unit,at', [
    ('day', '25:00:00'), ('day', '00:61:00'), ('day', '00:00:61'),
    ('day', '1:0:0'), ('day', '10:30Z'), ('hour', '10:30:00'),
    ('minute', '00:01'), ('second', '10:30'), ('week', '10:30'),
])
def test_invalid_time(unit, at):
    with pytest.raises(ScheduleValueError):
        getattr(every(), unit).at(at)


def test_invalid_configurations_are_not_registered():
    with pytest.raises(ScheduleError):
        every(5).to(4).minutes.do(Mock())
    with pytest.raises(ScheduleValueError):
        every().do(Mock())
    with pytest.raises(ScheduleError):
        schedule.Job(1).day.do(Mock())
    for unit, day in [('foo', None), ('days', 'monday'), ('weeks', 'bar')]:
        job = every()
        job.unit, job.start_day = unit, day
        with pytest.raises(ScheduleValueError):
            job.do(Mock())
    assert not schedule.jobs


def test_task_exception_leaves_job_due(clock):
    call = Mock(side_effect=[RuntimeError('retry me'), 'ok'])
    job = every().minute.do(call)
    clock.instant = job.next_run
    with pytest.raises(RuntimeError, match='retry me'):
        schedule.run_pending()
    assert job.last_run is None and job.should_run
    assert job.run() == 'ok'
    assert job.last_run == clock.instant and not job.should_run


@pytest.mark.parametrize('deadline', [
    '10:30', '10:30:00', '2024-01-03 10:30', '2024-01-03 10:30:00',
    dt.time(10, 30), dt.timedelta(minutes=30),
])
def test_inclusive_expiration(clock, deadline):
    call = Mock()
    job = every(15).minutes.until(deadline).do(call)
    assert job.cancel_after == clock(2024, 1, 3, 10, 30)
    clock.instant += dt.timedelta(minutes=15)
    schedule.run_pending()
    assert schedule.jobs == [job]
    clock.instant = job.cancel_after
    schedule.run_pending()
    assert call.call_count == 2 and not schedule.jobs


def test_expired_before_poll(clock):
    call = Mock()
    job = every().minute.until(clock(2024, 1, 3, 10, 5)).do(call)
    clock.instant = job.cancel_after + dt.timedelta(seconds=1)
    schedule.run_pending()
    call.assert_not_called()
    assert not schedule.jobs


@pytest.mark.parametrize('value,error', [
    (123, TypeError), ('123', ScheduleValueError), ('09:59', ScheduleValueError),
    (dt.timedelta(seconds=-1), ScheduleValueError),
])
def test_invalid_deadline(clock, value, error):
    with pytest.raises(error):
        every().hour.until(value)


def test_repeat_preserves_function_and_arguments():
    calls = []

    @repeat(every().day, 2, kind='daily')
    @repeat(every().hour)
    def record(count=1, kind='hourly'):
        calls.append((count, kind))

    schedule.run_all()
    record(3)
    assert calls == [(1, 'hourly'), (2, 'daily'), (3, 'hourly')]


def test_simultaneous_deadlines_can_submit_concurrent_work(clock):
    # Both workers must reach the barrier before either can finish.
    barrier = Barrier(2, timeout=5)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = []

        def submit():
            futures.append(pool.submit(barrier.wait))

        every().minute.do(submit)
        every().minute.do(submit)
        clock.instant += dt.timedelta(minutes=1)
        schedule.run_pending()
        assert {future.result() for future in futures} == {0, 1}


@pytest.mark.parametrize('zone,hour,minute', [
    ('Europe/London', 10, 30), ('Asia/Kolkata', 5, 0),
    (pytz.timezone('America/New_York'), 15, 30),
])
def test_zoned_wall_time(clock, zone, hour, minute):
    clock.instant = clock(2024, 1, 3, tzinfo=pytz.utc)
    call = Mock()
    job = every().day.at('10:30', zone).do(call)
    due = clock.instant.replace(hour=hour, minute=minute)
    assert job.next_run == due.astimezone().replace(tzinfo=None)
    clock.instant = due
    schedule.run_pending()
    call.assert_called_once_with()


def test_spring_forward_restores_wall_time_next_day(clock):
    clock.instant = clock(2024, 3, 30, 12, tzinfo=pytz.utc)
    job = every().day.at('02:30', 'Europe/Berlin').do(Mock())
    # The skipped 02:30 slot shifts forward to 03:30 CEST on March 31.
    due = clock(2024, 3, 31, 1, 30, tzinfo=pytz.utc)
    assert job.next_run == due.astimezone().replace(tzinfo=None)
    clock.instant = due
    schedule.run_pending()
    tomorrow = clock(2024, 4, 1, 0, 30, tzinfo=pytz.utc)
    assert job.next_run == tomorrow.astimezone().replace(tzinfo=None)
