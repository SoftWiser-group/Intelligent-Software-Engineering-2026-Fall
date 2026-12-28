"""In-process periodic scheduling with a fluent job configuration API."""

import datetime
import functools
import logging
import random
import re
import time
from datetime import datetime as _DateTime
from typing import Any, Callable, Hashable, List, Optional, Set, TypeVar, Union

__version__ = "0.1.0"

__all__ = [
    "CancelJob",
    "IntervalError",
    "Job",
    "ScheduleError",
    "ScheduleValueError",
    "Scheduler",
    "__version__",
    "cancel_job",
    "clear",
    "default_scheduler",
    "every",
    "get_jobs",
    "idle_seconds",
    "jobs",
    "next_run",
    "repeat",
    "run_all",
    "run_pending",
]

logger = logging.getLogger(__name__)
_UNITS = ("seconds", "minutes", "hours", "days", "weeks")
_WEEKDAYS = (
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"
)
_DEADLINE_FORMATS = (
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%H:%M:%S", "%H:%M"
)
_F = TypeVar("_F", bound=Callable[..., Any])


class ScheduleError(Exception):
    """Base exception for scheduling errors."""


class ScheduleValueError(ScheduleError):
    """A scheduling value is invalid."""


class IntervalError(ScheduleValueError):
    """An improper interval was used."""


class CancelJob:
    """Return this class or an instance from a job to unschedule it."""


class Scheduler:
    """Create and run a collection of periodic jobs."""

    def __init__(self) -> None:
        self.jobs: List[Job] = []

    def run_pending(self) -> None:
        """Run due jobs in order of their next run, once each."""
        for job in sorted(job for job in self.jobs if job.should_run):
            self._run_job(job)

    def run_all(self, delay_seconds: float = 0) -> None:
        """Run all registered jobs, pausing after each one."""
        for job in self.jobs[:]:
            self._run_job(job)
            time.sleep(delay_seconds)

    def get_jobs(self, tag: Optional[Hashable] = None) -> List["Job"]:
        """Return a list of jobs, optionally filtered by tag."""
        if tag is None:
            return self.jobs[:]
        return [job for job in self.jobs if tag in job.tags]

    def clear(self, tag: Optional[Hashable] = None) -> None:
        """Remove all jobs, or just the jobs with the given tag."""
        if tag is None:
            del self.jobs[:]
        else:
            self.jobs[:] = [job for job in self.jobs if tag not in job.tags]

    def cancel_job(self, job: "Job") -> None:
        """Remove a job if it is registered with this scheduler."""
        try:
            self.jobs.remove(job)
        except ValueError:
            logger.debug("Job is already absent: %s", job)

    def every(self, interval: int = 1) -> "Job":
        """Create an unconfigured job with the given interval."""
        return Job(interval, self)

    def _run_job(self, job: "Job") -> None:
        result = job.run()
        if result is CancelJob or isinstance(result, CancelJob):
            self.cancel_job(job)

    def get_next_run(
        self, tag: Optional[Hashable] = None
    ) -> Optional[datetime.datetime]:
        """Return the earliest scheduled time, optionally filtered by tag."""
        matching = self.get_jobs(tag)
        return min(matching).next_run if matching else None

    next_run = property(get_next_run)

    @property
    def idle_seconds(self) -> Optional[float]:
        """Return seconds until the next run, or None for an empty scheduler."""
        next_run = self.next_run
        if next_run is None:
            return None
        return (next_run - datetime.datetime.now()).total_seconds()


class Job:
    """A periodic task that registers with its scheduler when configured."""

    def __init__(self, interval: int, scheduler: Optional[Scheduler] = None) -> None:
        self.interval = interval
        self.latest: Optional[int] = None
        self.job_func: Optional[functools.partial] = None
        self.unit: Optional[str] = None
        self.at_time: Optional[datetime.time] = None
        self.at_time_zone: Optional[datetime.tzinfo] = None
        self.last_run: Optional[datetime.datetime] = None
        self.next_run: Optional[datetime.datetime] = None
        self.start_day: Optional[str] = None
        self.cancel_after: Optional[datetime.datetime] = None
        self.tags: Set[Hashable] = set()
        self.scheduler = scheduler

    def __lt__(self, other: "Job") -> bool:
        if self.next_run is None or other.next_run is None:
            raise ScheduleError("Cannot order jobs without a next run time")
        return self.next_run < other.next_run

    def _set_unit(self, unit: str, *, singular: bool = False) -> "Job":
        if singular and self.interval != 1:
            raise IntervalError(f"Use {unit} instead of {unit[:-1]} for this interval")
        self.unit = unit
        return self

    @property
    def second(self) -> "Job":
        return self._set_unit("seconds", singular=True)

    @property
    def seconds(self) -> "Job":
        return self._set_unit("seconds")

    @property
    def minute(self) -> "Job":
        return self._set_unit("minutes", singular=True)

    @property
    def minutes(self) -> "Job":
        return self._set_unit("minutes")

    @property
    def hour(self) -> "Job":
        return self._set_unit("hours", singular=True)

    @property
    def hours(self) -> "Job":
        return self._set_unit("hours")

    @property
    def day(self) -> "Job":
        return self._set_unit("days", singular=True)

    @property
    def days(self) -> "Job":
        return self._set_unit("days")

    @property
    def week(self) -> "Job":
        return self._set_unit("weeks", singular=True)

    @property
    def weeks(self) -> "Job":
        return self._set_unit("weeks")

    def _on_weekday(self, name: str) -> "Job":
        if self.interval != 1:
            raise IntervalError(
                f"Scheduling .{name}() jobs is only allowed for weekly jobs. "
                f"Using .{name}() on a job scheduled to run every 2 or more "
                "weeks is not supported."
            )
        self.start_day = name
        return self.weeks

    @property
    def monday(self) -> "Job":
        return self._on_weekday("monday")

    @property
    def tuesday(self) -> "Job":
        return self._on_weekday("tuesday")

    @property
    def wednesday(self) -> "Job":
        return self._on_weekday("wednesday")

    @property
    def thursday(self) -> "Job":
        return self._on_weekday("thursday")

    @property
    def friday(self) -> "Job":
        return self._on_weekday("friday")

    @property
    def saturday(self) -> "Job":
        return self._on_weekday("saturday")

    @property
    def sunday(self) -> "Job":
        return self._on_weekday("sunday")

    def to(self, latest: int) -> "Job":
        """Choose a fresh interval between interval and latest for each run."""
        self.latest = latest
        return self

    def at(self, time_str: str, tz: Union[str, datetime.tzinfo, None] = None) -> "Job":
        """Set a wall-clock time for a daily, weekday, hourly, or minute job.

        Daily and weekday jobs use HH:MM or HH:MM:SS, hourly jobs use
        MM:SS or :MM, and minute jobs use :SS.
        """
        if self.unit not in ("days", "hours", "minutes") and not (
            self.unit == "weeks" and self.start_day is not None
        ):
            raise ScheduleValueError("Invalid unit for .at()")
        if not isinstance(time_str, str):
            raise TypeError(".at() expects a time string")

        hour = minute = second = 0
        fields = time_str.split(":")
        if self.unit in ("days", "weeks"):
            if not re.fullmatch(r"[0-9]{2}:[0-9]{2}(?::[0-9]{2})?", time_str):
                raise ScheduleValueError("Expected HH:MM or HH:MM:SS")
            hour, minute = map(int, fields[:2])
            if len(fields) == 3:
                second = int(fields[2])
        elif self.unit == "hours":
            if not re.fullmatch(r"(?:[0-9]{2})?:[0-9]{2}", time_str):
                raise ScheduleValueError("Expected MM:SS or :MM")
            if fields[0]:
                minute, second = map(int, fields)
            else:
                minute = int(fields[1])
        else:
            if not re.fullmatch(r":[0-9]{2}", time_str):
                raise ScheduleValueError("Expected :SS")
            second = int(fields[1])

        try:
            at_time = datetime.time(hour, minute, second)
        except ValueError as exc:
            raise ScheduleValueError(str(exc)) from exc
        self.at_time_zone = _resolve_timezone(tz)
        self.at_time = at_time
        return self

    def tag(self, *tags: Hashable) -> "Job":
        """Attach unique hashable tags and return this job."""
        self.tags.update(set(tags))
        return self

    def until(
        self,
        until_time: Union[datetime.datetime, datetime.timedelta, datetime.time, str],
    ) -> "Job":
        """Set the latest permitted run time, inclusive."""
        now = datetime.datetime.now()
        if isinstance(until_time, _DateTime):
            deadline = until_time
        elif isinstance(until_time, datetime.timedelta):
            deadline = now + until_time
        elif isinstance(until_time, datetime.time):
            deadline = datetime.datetime.combine(now.date(), until_time)
        elif isinstance(until_time, str):
            deadline = _parse_deadline(until_time, now)
        else:
            raise TypeError(".until() expects a datetime, timedelta, time, or string")

        if deadline.tzinfo is not None:
            deadline = deadline.astimezone().replace(tzinfo=None)
        if deadline < now:
            raise ScheduleValueError("Cannot schedule a job to run until a past time")
        self.cancel_after = deadline
        return self

    def do(self, job_func: Callable[..., Any], *args: Any, **kwargs: Any) -> "Job":
        """Bind a callable and its arguments, then register the job."""
        if self.scheduler is None:
            raise ScheduleError("A job needs a scheduler before it can be registered")
        callback = functools.partial(job_func, *args, **kwargs)
        functools.update_wrapper(callback, job_func)
        self._schedule_next_run()
        self.job_func = callback
        self.scheduler.jobs.append(self)
        return self

    @property
    def should_run(self) -> bool:
        """Return whether this job is due at the current local time."""
        if self.next_run is None:
            raise ScheduleError("This job has no next run time")
        return datetime.datetime.now() >= self.next_run

    def run(self) -> Any:
        """Run the callable and update the job's execution timestamps."""
        if self._is_overdue(datetime.datetime.now()):
            return CancelJob
        if self.job_func is None:
            raise ScheduleError("This job has no callable")

        result = self.job_func()
        self.last_run = datetime.datetime.now()
        self._schedule_next_run()
        if self.next_run is not None and self._is_overdue(self.next_run):
            return CancelJob
        return result

    def _is_overdue(self, when: datetime.datetime) -> bool:
        return self.cancel_after is not None and when > self.cancel_after

    def _schedule_next_run(self) -> None:
        unit = self.unit
        if unit is None or unit not in _UNITS:
            raise ScheduleValueError(f"Invalid time unit: {unit!r}")
        if not isinstance(self.interval, int) or self.interval < 1:
            raise IntervalError("The interval must be a positive integer")
        if self.latest is not None:
            if not isinstance(self.latest, int) or self.latest < self.interval:
                raise IntervalError("The upper limit must be at least the interval")
            interval = random.randint(self.interval, self.latest)
        else:
            interval = self.interval

        zone = self.at_time_zone
        now = datetime.datetime.now(zone) if zone else datetime.datetime.now()
        wall_time = now.replace(tzinfo=None) if zone else now
        if self.start_day is not None:
            if unit != "weeks" or self.start_day not in _WEEKDAYS:
                raise ScheduleValueError("A valid start day requires the weeks unit")
            offset = (_WEEKDAYS.index(self.start_day) - wall_time.weekday()) % 7
            wall_time += datetime.timedelta(days=offset)
        if self.at_time is not None:
            wall_time = self._move_to_at_time(wall_time)

        period = datetime.timedelta(**{unit: interval})
        if interval != 1:
            wall_time += period
        if zone is None:
            while wall_time <= now:
                wall_time += period
            self.next_run = wall_time
        else:
            now_utc = now.astimezone(datetime.timezone.utc)
            candidate = _resolve_wall_time(wall_time, zone)
            while candidate.astimezone(datetime.timezone.utc) <= now_utc:
                wall_time += period
                candidate = _resolve_wall_time(wall_time, zone)
            self.next_run = candidate.astimezone().replace(tzinfo=None)

    def _move_to_at_time(self, when: datetime.datetime) -> datetime.datetime:
        at_time = self.at_time
        assert at_time is not None
        if self.unit in ("days", "weeks"):
            when = when.replace(hour=at_time.hour, minute=at_time.minute)
        elif self.unit == "hours":
            when = when.replace(minute=at_time.minute)
        return when.replace(second=at_time.second, microsecond=0)


def _parse_deadline(text: str, now: datetime.datetime) -> datetime.datetime:
    for date_format in _DEADLINE_FORMATS:
        try:
            parsed = datetime.datetime.strptime(text, date_format)
        except ValueError:
            continue
        if date_format.startswith("%H"):
            return datetime.datetime.combine(now.date(), parsed.time())
        return parsed
    raise ScheduleValueError(f"Invalid deadline: {text!r}")


def _resolve_timezone(tz: Union[str, datetime.tzinfo, None]) -> Optional[datetime.tzinfo]:
    if tz is None or isinstance(tz, datetime.tzinfo):
        return tz
    if not isinstance(tz, str):
        raise TypeError("A time zone must be a name or a tzinfo instance")

    try:
        import pytz
    except ImportError:
        # Python 3.9 and later can also use the system's IANA time zone data.
        try:
            from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        except ImportError as exc:
            raise ScheduleValueError("Install schedule[timezone] for named zones") from exc
        try:
            return ZoneInfo(tz)
        except ZoneInfoNotFoundError as exc:
            raise ScheduleValueError(f"Unknown time zone: {tz!r}") from exc

    try:
        return pytz.timezone(tz)
    except pytz.UnknownTimeZoneError as exc:
        raise ScheduleValueError(f"Unknown time zone: {tz!r}") from exc


def _resolve_wall_time(
    when: datetime.datetime, zone: datetime.tzinfo
) -> datetime.datetime:
    """Use the first occurrence in a fold and shift forward across a gap."""
    localize = getattr(zone, "localize", None)
    if localize is not None:
        candidates = (localize(when, is_dst=True), localize(when, is_dst=False))
    else:
        candidates = (when.replace(tzinfo=zone, fold=0), when.replace(tzinfo=zone, fold=1))
    utc_times = sorted(candidate.astimezone(datetime.timezone.utc) for candidate in candidates)
    for instant in utc_times:
        # A round trip through UTC yields an actual local time for each offset.
        if instant.astimezone(zone).replace(tzinfo=None) >= when:
            return instant
    return utc_times[-1]


def repeat(job: Job, *args: Any, **kwargs: Any) -> Callable[[_F], _F]:
    """Schedule a decorated callable and return it unchanged."""
    def _schedule_decorator(decorated_function: _F) -> _F:
        job.do(decorated_function, *args, **kwargs)
        return decorated_function

    return _schedule_decorator


def every(interval: int = 1) -> Job:
    """Create a job for the default scheduler."""
    return default_scheduler.every(interval)


def run_pending() -> None:
    """Run due jobs on the default scheduler."""
    default_scheduler.run_pending()


def run_all(delay_seconds: float = 0) -> None:
    """Run all jobs on the default scheduler."""
    default_scheduler.run_all(delay_seconds)


def get_jobs(tag: Optional[Hashable] = None) -> List[Job]:
    """Return the default scheduler's jobs, optionally filtered by tag."""
    return default_scheduler.get_jobs(tag)


def clear(tag: Optional[Hashable] = None) -> None:
    """Clear the default scheduler's jobs, optionally filtered by tag."""
    default_scheduler.clear(tag)


def cancel_job(job: Job) -> None:
    """Remove a job from the default scheduler."""
    default_scheduler.cancel_job(job)


def next_run(tag: Optional[Hashable] = None) -> Optional[datetime.datetime]:
    """Return the next run time on the default scheduler."""
    return default_scheduler.get_next_run(tag)


def idle_seconds() -> Optional[float]:
    """Return how long the default scheduler has until its next run."""
    return default_scheduler.idle_seconds


default_scheduler = Scheduler()
jobs = default_scheduler.jobs
