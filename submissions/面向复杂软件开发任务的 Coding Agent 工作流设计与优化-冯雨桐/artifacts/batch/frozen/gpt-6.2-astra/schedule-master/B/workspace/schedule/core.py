"""Periodic job definitions and next-run calculation."""
from __future__ import annotations

import datetime
import functools
import random
import re
import time
from typing import Hashable, List, Optional

_DATETIME_TYPE = datetime.datetime
_UTC = datetime.timezone.utc


def _local_time(instant: datetime.datetime) -> datetime.datetime:
    # fromtimestamp preserves fold on the second occurrence of a local time.
    return _DATETIME_TYPE.fromtimestamp(instant.timestamp())


def _wall_time_utc(target: datetime.datetime, zone) -> datetime.datetime:
    if zone is not None:
        if hasattr(zone, "localize"):
            target = zone.localize(target)
        else:
            target = target.replace(tzinfo=zone)
    return target.astimezone(_UTC)


class ScheduleError(Exception):
    """Base scheduling error."""


class ScheduleValueError(ScheduleError):
    """Invalid scheduling configuration."""


class IntervalError(ScheduleValueError):
    """A time unit was used with an incompatible interval."""


class CancelJob:
    """Return this marker from a callable to request cancellation."""


_UNITS = ("seconds", "minutes", "hours", "days", "weeks")
_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


class Scheduler:
    """Own a collection of configured jobs."""

    def __init__(self):
        self.jobs: List[Job] = []

    def every(self, interval: int = 1) -> Job:
        return Job(interval, self)

    def run_pending(self) -> None:
        """Run each currently due job once, earliest deadline first."""
        for job in sorted(job for job in self.jobs if job.should_run):
            self._run_job(job)

    def run_all(self, delay_seconds: float = 0) -> None:
        """Run a snapshot of the registered jobs in registration order."""
        for index, job in enumerate(self.jobs[:]):
            if index and delay_seconds:
                time.sleep(delay_seconds)
            self._run_job(job)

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
        try:
            self.jobs.remove(job)
        except ValueError:
            pass  # Already cancelled or registered with another scheduler

    def get_next_run(self, tag: Optional[Hashable] = None) -> Optional[datetime.datetime]:
        first = min(self.get_jobs(tag), default=None)
        return first.next_run if first is not None else None

    next_run = property(get_next_run)

    @property
    def idle_seconds(self) -> Optional[float]:
        first = min(self.jobs, default=None)
        if first is None:
            return None
        return (first._next_run_utc - datetime.datetime.now(_UTC)).total_seconds()


def _unit_property(unit, singular=False):
    @property
    def select(job):
        if singular and job.interval != 1:
            raise IntervalError(f"Use .{unit} for intervals other than one")
        job.unit = unit
        job.start_day = None
        return job

    return select


def _weekday_property(day):
    @property
    def select(job):
        if job.interval != 1:
            raise IntervalError(
                f"Scheduling .{day}() jobs is only allowed for weekly jobs. "
                f"Using .{day}() on a job scheduled to run every 2 or more "
                "weeks is not supported."
            )
        job.unit = "weeks"
        job.start_day = day
        return job

    return select


def _timezone(tz):
    if tz is None or isinstance(tz, datetime.tzinfo):
        return tz
    if not isinstance(tz, str):
        raise ScheduleValueError("Expected a time zone name or tzinfo object")
    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    except ImportError:  # Python 3.7 and 3.8
        pass
    else:
        try:
            return ZoneInfo(tz)
        except ZoneInfoNotFoundError:
            pass  # System zone database unavailable or missing this name

    import pytz

    try:
        return pytz.timezone(tz)
    except pytz.UnknownTimeZoneError as exc:
        raise ScheduleValueError(f"Unknown time zone: {tz}") from exc


class Job:
    """Configure a periodic callable, then register it with do()."""

    def __init__(self, interval: int, scheduler: Optional[Scheduler] = None):
        if not isinstance(interval, int) or interval <= 0:
            raise IntervalError("Expected a positive integer interval")
        self.scheduler = scheduler
        self.interval = interval
        self.latest: Optional[int] = None
        self.unit: Optional[str] = None
        self.start_day: Optional[str] = None
        self.at_time: Optional[datetime.time] = None
        self.at_time_zone = None
        self.last_run: Optional[datetime.datetime] = None
        self._next_run_utc: Optional[datetime.datetime] = None
        self.job_func: Optional[functools.partial] = None
        self.cancel_after: Optional[datetime.datetime] = None
        self.tags = set()

    second = _unit_property("seconds", singular=True)
    minute = _unit_property("minutes", singular=True)
    hour = _unit_property("hours", singular=True)
    day = _unit_property("days", singular=True)
    week = _unit_property("weeks", singular=True)
    seconds, minutes, hours, days, weeks = map(_unit_property, _UNITS)
    monday, tuesday, wednesday, thursday, friday, saturday, sunday = map(
        _weekday_property, _WEEKDAYS
    )

    def to(self, latest: int) -> Job:
        """Choose a new interval through latest, inclusive, on each pass."""
        self.latest = latest
        return self

    def at(self, time_str: str, tz=None) -> Job:
        """Set a daily or weekday HH:MM[:SS], hourly MM:SS or :MM, or minutely :SS."""
        if not isinstance(time_str, str):
            raise TypeError("Expected a time string")
        if self.unit == "days" or (self.unit == "weeks" and self.start_day):
            pattern = r"(?P<h>[0-9]{2}):(?P<m>[0-9]{2})(?::(?P<s>[0-9]{2}))?"
        elif self.unit == "hours":
            pattern = (r":(?P<m>[0-9]{2})" if time_str.startswith(":") else
                       r"(?P<m>[0-9]{2}):(?P<s>[0-9]{2})")
        elif self.unit == "minutes":
            pattern = r":(?P<s>[0-9]{2})"
        else:
            raise ScheduleValueError("at() requires minutes, hours, days or a weekday")
        match = re.fullmatch(pattern, time_str)
        if match is None:
            raise ScheduleValueError(f"Invalid time format: {time_str!r}")
        fields = match.groupdict(default="0")
        try:
            clock = datetime.time(*(int(fields.get(k, 0)) for k in ("h", "m", "s")))
        except ValueError as exc:
            raise ScheduleValueError(str(exc)) from exc
        self.at_time_zone = _timezone(tz)
        self.at_time = clock
        return self

    def do(self, job_func, *args, **kwargs) -> Job:
        """Bind the callable and register this job after calculating its first run."""
        if self.scheduler is None:
            raise ScheduleError("Registration requires a scheduler")
        bound = functools.partial(job_func, *args, **kwargs)
        self._schedule_next_run()
        self.job_func = bound
        if self not in self.scheduler.jobs:
            self.scheduler.jobs.append(self)
        return self

    def tag(self, *tags: Hashable) -> Job:
        """Attach unique tags. Validate the whole group before adding any."""
        self.tags.update(set(tags))
        return self

    def until(self, until_time) -> Job:
        """Allow runs up to and including a local deadline."""
        now = datetime.datetime.now(_UTC)
        if isinstance(until_time, str):
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%H:%M:%S", "%H:%M"):
                try:
                    stamp = datetime.datetime.strptime(until_time, fmt)
                except ValueError:
                    continue
                until_time = stamp if fmt.startswith("%Y") else stamp.time()
                break
            else:
                raise ScheduleValueError(f"Invalid deadline: {until_time!r}")

        if isinstance(until_time, datetime.time):
            deadline = datetime.datetime.combine(_local_time(now).date(), until_time)
        elif isinstance(until_time, datetime.timedelta):
            deadline = now + until_time
        elif isinstance(until_time, _DATETIME_TYPE):
            deadline = until_time
        else:
            raise TypeError("Expected a datetime, time, timedelta or deadline string")
        deadline = deadline.astimezone(_UTC)
        if deadline < now:
            raise ScheduleValueError("Deadline is in the past")
        self.cancel_after = _local_time(deadline)
        return self

    @property
    def next_run(self) -> Optional[datetime.datetime]:
        if self._next_run_utc is None:
            return None
        return _local_time(self._next_run_utc)

    @next_run.setter
    def next_run(self, value: Optional[datetime.datetime]) -> None:
        self._next_run_utc = None if value is None else value.astimezone(_UTC)

    def __lt__(self, other):
        if not isinstance(other, Job):
            return NotImplemented
        return self._next_run_utc < other._next_run_utc

    @property
    def should_run(self) -> bool:
        return self._next_run_utc is not None and self._next_run_utc <= datetime.datetime.now(_UTC)

    def run(self):
        """Invoke the callable and schedule its next run after it returns."""
        if self.job_func is None:
            raise ScheduleError("Configure a callable with do() before running a job")
        if self.cancel_after is not None and datetime.datetime.now(_UTC) > self.cancel_after.astimezone(_UTC):
            return CancelJob
        result = self.job_func()
        self.last_run = datetime.datetime.now()
        self._schedule_next_run()
        if self.cancel_after is not None and self._next_run_utc > self.cancel_after.astimezone(_UTC):
            return CancelJob
        return result

    def _schedule_next_run(self) -> None:
        if self.unit not in _UNITS:
            raise ScheduleValueError(f"Invalid unit: {self.unit!r}")
        if self.start_day is not None and (
            self.unit != "weeks" or self.start_day not in _WEEKDAYS
        ):
            raise ScheduleValueError("Expected a weekday on a weekly job")

        interval = self.interval
        if self.latest is not None:
            if not isinstance(self.latest, int) or self.latest < interval:
                raise ScheduleError("Upper interval bound must be an integer >= interval")
            interval = random.randint(interval, self.latest)
        period = datetime.timedelta(**{self.unit: interval})

        now = datetime.datetime.now(_UTC)
        if self.at_time is None and self.unit in ("seconds", "minutes", "hours"):
            self._next_run_utc = now + period
            return

        # Calendar rules advance the date in the requested wall-clock zone.
        zone = self.at_time_zone
        wall_now = now.astimezone(zone).replace(tzinfo=None) if zone else _local_time(now)
        target = wall_now
        if self.start_day:
            days = (_WEEKDAYS.index(self.start_day) - target.weekday()) % 7
            target += datetime.timedelta(days=days)
        if self.at_time:
            clock = self.at_time
            target = target.replace(second=clock.second, microsecond=0)
            if self.unit != "minutes":
                target = target.replace(minute=clock.minute)
            if self.unit in ("days", "weeks"):
                target = target.replace(hour=clock.hour)
        if interval > 1:
            target += period
        deadline = _wall_time_utc(target, zone)
        while deadline <= now:
            target += period
            deadline = _wall_time_utc(target, zone)
        self._next_run_utc = deadline


def repeat(job: Job, *args, **kwargs):
    """Register the decorated function and preserve its ordinary call behavior."""
    def register(function):
        job.do(function, *args, **kwargs)
        return function

    return register
