"""In-process scheduling primitives."""
from __future__ import annotations

import datetime
import functools
import random
import re
import time
from typing import Any, Callable, Hashable, List, Optional, Set, TypeVar, Union

import pytz


class ScheduleError(Exception):
    """Base scheduling exception."""


class ScheduleValueError(ScheduleError):
    """A job configuration contains an invalid value."""


class IntervalError(ScheduleValueError):
    """The interval is incompatible with the requested schedule."""


class CancelJob:
    """Return this class or an instance from a callback to cancel its job."""


class Scheduler:
    """An independent collection of jobs driven by calls to run_pending."""

    def __init__(self) -> None:
        self.jobs: List[Job] = []

    def every(self, interval: int = 1) -> Job:
        return Job(interval, self)

    def run_pending(self) -> None:
        """Run each due job once, earliest deadline first."""
        for job in sorted(job for job in self.jobs if job.should_run):
            self._run_job(job)

    def run_all(self, delay_seconds: float = 0) -> None:
        for job in self.jobs[:]:
            self._run_job(job)
            time.sleep(delay_seconds)

    def _run_job(self, job: Job) -> None:
        result = job.run()
        if result is CancelJob or isinstance(result, CancelJob):
            self.cancel_job(job)

    def get_jobs(self, tag: Optional[Hashable] = None) -> List[Job]:
        if tag is None:
            return self.jobs[:]
        return [job for job in self.jobs if tag in job.tags]

    def clear(self, tag: Optional[Hashable] = None) -> None:
        if tag is None:
            self.jobs.clear()
        else:
            self.jobs[:] = [job for job in self.jobs if tag not in job.tags]

    def cancel_job(self, job: Job) -> None:
        if job in self.jobs:
            self.jobs.remove(job)

    def get_next_run(self, tag: Optional[Hashable] = None) -> Optional[datetime.datetime]:
        candidates = self.get_jobs(tag)
        return min(candidates).next_run if candidates else None

    next_run = property(get_next_run)

    @property
    def idle_seconds(self) -> Optional[float]:
        upcoming = self.next_run
        if upcoming is None:
            return None
        return (upcoming - datetime.datetime.now()).total_seconds()


_WEEKDAYS = ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')
_UNITS = ('seconds', 'minutes', 'hours', 'days', 'weeks')


def _unit_property(unit: str, singular: bool = False) -> property:
    def select(job: Job) -> Job:
        if singular and job.interval != 1:
            raise IntervalError(f'Use {unit} for intervals other than one')
        job.unit = unit
        job.start_day = None
        return job

    return property(select)


def _weekday_property(day: str) -> property:
    def select(job: Job) -> Job:
        if job.interval != 1:
            raise IntervalError(
                f'Scheduling .{day}() jobs is only allowed for weekly jobs. '
                f'Using .{day}() on a job scheduled to run every 2 or more '
                'weeks is not supported.'
            )
        job.unit = 'weeks'
        job.start_day = day
        return job

    return property(select)


class Job:
    """Build a periodic schedule, then register a callable using do()."""

    second = _unit_property('seconds', singular=True)
    minute = _unit_property('minutes', singular=True)
    hour = _unit_property('hours', singular=True)
    day = _unit_property('days', singular=True)
    week = _unit_property('weeks', singular=True)
    seconds = _unit_property('seconds')
    minutes = _unit_property('minutes')
    hours = _unit_property('hours')
    days = _unit_property('days')
    weeks = _unit_property('weeks')
    monday = _weekday_property('monday')
    tuesday = _weekday_property('tuesday')
    wednesday = _weekday_property('wednesday')
    thursday = _weekday_property('thursday')
    friday = _weekday_property('friday')
    saturday = _weekday_property('saturday')
    sunday = _weekday_property('sunday')

    def __init__(self, interval: int, scheduler: Optional[Scheduler] = None):
        if not isinstance(interval, int) or interval <= 0:
            raise IntervalError('Interval must be a positive integer')
        self.interval = interval
        self.scheduler = scheduler
        self.unit: Optional[str] = None
        self.latest: Optional[int] = None
        self.start_day: Optional[str] = None
        self.at_time: Optional[datetime.time] = None
        self.at_time_zone: Optional[pytz.BaseTzInfo] = None
        self.cancel_after: Optional[datetime.datetime] = None
        self.last_run: Optional[datetime.datetime] = None
        self.next_run: Optional[datetime.datetime] = None
        self.job_func: Optional[functools.partial] = None
        self.tags: Set[Hashable] = set()

    def __lt__(self, other: Job) -> bool:
        assert self.next_run is not None and other.next_run is not None
        return self.next_run < other.next_run

    def tag(self, *tags: Hashable) -> Job:
        """Add unique, hashable identifiers to this job."""
        self.tags.update(set(tags))
        return self

    def to(self, latest: int) -> Job:
        self.latest = latest
        return self

    def at(self, time_str: str, tz: Optional[Union[str, pytz.BaseTzInfo]] = None) -> Job:
        """Set the wall-clock time within a day, hour, or minute."""
        if self.unit == 'days' or self.start_day is not None:
            pattern = r'(?P<h>[01][0-9]|2[0-3]):(?P<m>[0-5][0-9])(?::(?P<s>[0-5][0-9]))?'
        elif self.unit == 'hours':
            pattern = r'(?::(?P<m>[0-5][0-9])|(?P<mm>[0-5][0-9]):(?P<s>[0-5][0-9]))'
        elif self.unit == 'minutes':
            pattern = r':(?P<s>[0-5][0-9])'
        else:
            raise ScheduleValueError('at() requires a weekday, day, hour, or minute')
        match = re.fullmatch(pattern, time_str)
        if match is None:
            raise ScheduleValueError(f'Invalid time {time_str!r} for {self.unit}')
        fields = match.groupdict()
        clock_time = datetime.time(int(fields.get('h') or 0),
                                   int(fields.get('m') or fields.get('mm') or 0),
                                   int(fields.get('s') or 0))
        if isinstance(tz, str):
            tz = pytz.timezone(tz)
        elif tz is not None and not isinstance(tz, pytz.BaseTzInfo):
            raise ScheduleValueError('Expected a timezone name or pytz timezone')
        self.at_time_zone = tz
        self.at_time = clock_time
        return self

    def until(self, until_time: Union[datetime.datetime, datetime.timedelta, datetime.time, str]) -> Job:
        """Use an inclusive local deadline for this job."""
        now = datetime.datetime.now()
        if isinstance(until_time, str):
            for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d', '%H:%M:%S', '%H:%M'):
                try:
                    parsed = datetime.datetime.strptime(until_time, fmt)
                except ValueError:
                    continue
                until_time = parsed.time() if fmt.startswith('%H') else parsed
                break
            else:
                raise ScheduleValueError(f'Invalid deadline {until_time!r}')
        if isinstance(until_time, datetime.timedelta):
            deadline = now + until_time
        elif isinstance(until_time, datetime.time):
            deadline = datetime.datetime.combine(now.date(), until_time)
        elif isinstance(until_time, datetime.datetime):
            deadline = until_time
        else:
            raise TypeError('Expected a datetime, time, timedelta, or deadline string')
        if deadline < now:
            raise ScheduleValueError('Deadline is in the past')
        self.cancel_after = deadline
        return self

    def do(self, job_func: Callable[..., Any], *args: Any, **kwargs: Any) -> Job:
        if self.scheduler is None:
            raise ScheduleError('Job needs a scheduler for registration')
        callback = functools.partial(job_func, *args, **kwargs)
        functools.update_wrapper(callback, job_func)
        self._schedule_next_run()
        self.job_func = callback
        self.scheduler.jobs.append(self)
        return self

    @property
    def should_run(self) -> bool:
        assert self.next_run is not None
        return datetime.datetime.now() >= self.next_run

    def run(self) -> Any:
        """Run the callback and update its schedule after a successful return."""
        if self.cancel_after is not None and datetime.datetime.now() > self.cancel_after:
            return CancelJob
        assert self.job_func is not None
        result = self.job_func()
        self.last_run = datetime.datetime.now()
        self._schedule_next_run()
        if self.cancel_after is not None and self.next_run > self.cancel_after:
            return CancelJob
        return result

    def _align_wall_time(self, wall: datetime.datetime) -> datetime.datetime:
        if self.start_day is not None:
            days_ahead = (_WEEKDAYS.index(self.start_day) - wall.weekday()) % 7
            wall += datetime.timedelta(days=days_ahead)
        at = self.at_time
        if at is not None:
            if self.unit in ('days', 'weeks'):
                wall = wall.replace(hour=at.hour)
            if self.unit != 'minutes':
                wall = wall.replace(minute=at.minute)
            wall = wall.replace(second=at.second, microsecond=0)
        return wall

    def _localize(self, wall: datetime.datetime) -> datetime.datetime:
        zone = self.at_time_zone
        if zone is None:
            return wall
        try:
            return zone.localize(wall, is_dst=None)
        except pytz.NonExistentTimeError:
            # Advance by the clock-change gap for a skipped wall time.
            instant = max(zone.localize(wall, is_dst=dst) for dst in (True, False))
            return zone.normalize(instant)
        except pytz.AmbiguousTimeError:
            # Pick the first occurrence of a repeated wall time.
            return min(zone.localize(wall, is_dst=dst) for dst in (True, False))

    def _schedule_next_run(self) -> None:
        if self.unit not in _UNITS:
            raise ScheduleValueError(f'Invalid time unit {self.unit!r}')
        if self.start_day is not None and (self.unit != 'weeks' or self.start_day not in _WEEKDAYS):
            raise ScheduleValueError('Expected a weekday on a weekly job')
        interval = self.interval
        if self.latest is not None:
            if not isinstance(self.latest, int) or self.latest < interval:
                raise ScheduleError('Upper interval must be an integer at least as large as the interval')
            interval = random.randint(interval, self.latest)
        period = datetime.timedelta(**{self.unit: interval})
        now = datetime.datetime.now(self.at_time_zone)
        wall = self._align_wall_time(now.replace(tzinfo=None))
        if interval > 1:
            wall += period
        candidate = self._localize(wall)
        while candidate <= now:
            wall += period
            candidate = self._localize(wall)
        if self.at_time_zone is not None:
            candidate = candidate.astimezone().replace(tzinfo=None)
        self.next_run = candidate


_Func = TypeVar('_Func', bound=Callable[..., Any])


def repeat(job: Job, *args: Any, **kwargs: Any) -> Callable[[_Func], _Func]:
    """Register a decorated function and return the original callable."""
    def register(func: _Func) -> _Func:
        job.do(func, *args, **kwargs)
        return func

    return register
