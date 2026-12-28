"""In-process scheduling for Python callables."""

import datetime
import functools
import logging
import random
import re
import time
from typing import Any, Callable, Hashable, List, Optional, Set, TypeVar, Union

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "CancelJob",
    "IntervalError",
    "Job",
    "ScheduleError",
    "ScheduleValueError",
    "Scheduler",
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
_TIME_UNITS = ("seconds", "minutes", "hours", "days", "weeks")
_WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
_AT_FORMATS = {
    "days": r"[0-9]{2}:[0-9]{2}(?::[0-9]{2})?",
    "hours": r"(?:[0-9]{2})?:[0-9]{2}",
    "minutes": r":[0-9]{2}",
}
_DATETIME = datetime.datetime
_UTC = datetime.timezone.utc
_F = TypeVar("_F", bound=Callable[..., Any])


def _resolve_zone(zone: Union[str, datetime.tzinfo]) -> datetime.tzinfo:
    if isinstance(zone, datetime.tzinfo):
        return zone
    if not isinstance(zone, str):
        raise ScheduleValueError("Timezone must be a name or a tzinfo object")
    if zone == "UTC":
        return _UTC
    try:
        import pytz
    except ImportError:
        try:
            from zoneinfo import ZoneInfo
        except ImportError as exc:
            raise ImportError("Install schedule[timezone] to use named time zones") from exc
        lookup = ZoneInfo
    else:
        lookup = pytz.timezone
    try:
        return lookup(zone)
    except (KeyError, ValueError) as exc:
        raise ScheduleValueError(f"Unknown timezone: {zone!r}") from exc


def _wall_time_as_utc(wall_time: datetime.datetime, zone: datetime.tzinfo) -> datetime.datetime:
    # Consider both offsets at a transition. Use the first occurrence of an
    # ambiguous wall time, or shift a nonexistent wall time forward by the gap.
    localize = getattr(zone, "localize", None)
    if localize is None:
        candidates = [wall_time.replace(tzinfo=zone, fold=fold) for fold in (0, 1)]
    else:
        candidates = [localize(wall_time, is_dst=is_dst) for is_dst in (True, False)]
    instants = [candidate.astimezone(_UTC) for candidate in candidates]
    matching = [
        instant for instant in instants
        if instant.astimezone(zone).replace(tzinfo=None) == wall_time
    ]
    return min(matching) if matching else max(instants)


class ScheduleError(Exception):
    """Base exception for scheduler errors."""


class ScheduleValueError(ScheduleError):
    """A scheduling value was invalid."""


class IntervalError(ScheduleValueError):
    """An improper interval was used."""


class CancelJob:
    """Return this class or an instance from a callback to cancel its job."""


class Scheduler:
    """Create, track, and execute a collection of scheduled jobs."""

    def __init__(self) -> None:
        self.jobs: List[Job] = []

    def every(self, interval: int = 1) -> "Job":
        """Create an unconfigured job with the given interval."""
        return Job(interval, self)

    def run_pending(self) -> None:
        """Run each due job once, in next-run order, without catching up."""
        for job in sorted(job for job in self.jobs if job.should_run):
            self._run_job(job)

    def run_all(self, delay_seconds: int = 0) -> None:
        """Run a snapshot of all jobs, sleeping after each execution."""
        logger.debug("Running all %i jobs with %ss delay", len(self.jobs), delay_seconds)
        for job in self.jobs[:]:
            self._run_job(job)
            time.sleep(delay_seconds)

    def _run_job(self, job: "Job") -> None:
        result = job.run()
        if result is CancelJob or isinstance(result, CancelJob):
            self.cancel_job(job)

    def get_jobs(self, tag: Optional[Hashable] = None) -> List["Job"]:
        """Return a new list of jobs, optionally filtered by tag."""
        if tag is None:
            return self.jobs[:]
        return [job for job in self.jobs if tag in job.tags]

    def clear(self, tag: Optional[Hashable] = None) -> None:
        """Remove jobs with the given tag, or all jobs if omitted."""
        if tag is None:
            self.jobs.clear()
        else:
            self.jobs[:] = [job for job in self.jobs if tag not in job.tags]

    def cancel_job(self, job: "Job") -> None:
        """Remove a job if it is registered with this scheduler."""
        try:
            self.jobs.remove(job)
        except ValueError:
            pass

    def get_next_run(self, tag: Optional[Hashable] = None) -> Optional[datetime.datetime]:
        """Return the earliest next run among jobs matching the tag."""
        jobs = self.get_jobs(tag)
        return min(jobs).next_run if jobs else None

    next_run = property(get_next_run)

    @property
    def idle_seconds(self) -> Optional[float]:
        """Return seconds until the next run, or None if there are no jobs."""
        if not self.jobs:
            return None
        return min(self.jobs)._seconds_until_run()


class Job:
    """A periodic callable configured through a scheduler's builder API."""

    def __init__(self, interval: int, scheduler: Optional[Scheduler] = None) -> None:
        self.interval: int = interval
        self.latest: Optional[int] = None
        self.job_func: Optional[functools.partial] = None
        self.unit: Optional[str] = None
        self.at_time: Optional[datetime.time] = None
        self.at_time_zone: Optional[datetime.tzinfo] = None
        self.last_run: Optional[datetime.datetime] = None
        self._next_run: Optional[datetime.datetime] = None
        self._next_run_utc: Optional[datetime.datetime] = None
        self.start_day: Optional[str] = None
        self.cancel_after: Optional[datetime.datetime] = None
        self.tags: Set[Hashable] = set()
        self.scheduler: Optional[Scheduler] = scheduler

    @property
    def next_run(self) -> Optional[datetime.datetime]:
        """The next run as a naive datetime in the system's local time."""
        return self._next_run

    @next_run.setter
    def next_run(self, value: Optional[datetime.datetime]) -> None:
        self._next_run = value
        self._next_run_utc = None

    @property
    def _comparison_time(self) -> Optional[datetime.datetime]:
        return self._next_run_utc or self.next_run

    def __lt__(self, other: "Job") -> bool:
        if not isinstance(other, Job):
            return NotImplemented
        left, right = self._comparison_time, other._comparison_time
        if left is None or right is None:
            raise ScheduleError("Jobs must have a next run before they can be ordered")
        return left.astimezone(_UTC) < right.astimezone(_UTC)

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

    def _validate_weekday_interval(self, weekday: str, latest: Optional[int]) -> None:
        if self.interval != 1 or (latest is not None and latest > 1):
            raise IntervalError(
                f"Scheduling .{weekday}() jobs is only allowed for weekly jobs. "
                f"Using .{weekday}() on a job scheduled to run every 2 or more "
                "weeks is not supported."
            )

    def _on_weekday(self, weekday: str) -> "Job":
        self._validate_weekday_interval(weekday, self.latest)
        self.start_day = weekday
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

    def at(self, time_str: str, tz: Optional[Union[str, datetime.tzinfo]] = None) -> "Job":
        """Run at a wall time within the day, hour, or minute being scheduled."""
        self._validate_weekday()
        unit = "days" if self.start_day is not None else self.unit
        pattern = _AT_FORMATS.get(unit) if unit is not None else None
        if pattern is None:
            raise ScheduleValueError("Use .at() with a day, weekday, hour, or minute")
        if not isinstance(time_str, str):
            raise TypeError("The time passed to .at() must be a string")
        if re.fullmatch(pattern, time_str) is None:
            raise ScheduleValueError(f"Invalid time format for {unit}: {time_str!r}")

        fields = time_str.split(":")
        if unit == "days":
            hour, minute = int(fields[0]), int(fields[1])
            second = int(fields[2]) if len(fields) == 3 else 0
        elif unit == "hours":
            hour = 0
            if fields[0]:
                minute, second = int(fields[0]), int(fields[1])
            else:
                minute, second = int(fields[1]), 0
        else:
            hour, minute, second = 0, 0, int(fields[1])

        try:
            at_time = datetime.time(hour, minute, second)
        except ValueError as exc:
            raise ScheduleValueError(f"Invalid time: {time_str!r}") from exc
        self.at_time_zone = _resolve_zone(tz) if tz is not None else None
        self.at_time = at_time
        return self

    def to(self, latest: int) -> "Job":
        """Choose each interval from the inclusive range of interval to latest."""
        if self.start_day is not None:
            self._validate_weekday_interval(self.start_day, latest)
        self.latest = latest
        return self

    def until(
        self, until_time: Union[datetime.datetime, datetime.timedelta, datetime.time, str]
    ) -> "Job":
        """Allow executions up to and including the specified deadline."""
        now = datetime.datetime.now()
        if isinstance(until_time, _DATETIME):
            deadline = until_time
        elif isinstance(until_time, datetime.timedelta):
            deadline = now + until_time
        elif isinstance(until_time, datetime.time):
            deadline = _DATETIME.combine(now.date(), until_time)
        elif isinstance(until_time, str):
            deadline = self._parse_deadline(until_time, now.date())
        else:
            raise TypeError("The deadline must be a datetime, timedelta, time, or string")
        if self._is_after(now, deadline):
            raise ScheduleValueError("The deadline must not be in the past")
        self.cancel_after = deadline
        return self

    @staticmethod
    def _parse_deadline(value: str, today: datetime.date) -> datetime.datetime:
        for date_format in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return _DATETIME.strptime(value, date_format)
            except ValueError:
                continue
        for time_format in ("%H:%M:%S", "%H:%M"):
            try:
                return _DATETIME.combine(today, _DATETIME.strptime(value, time_format).time())
            except ValueError:
                continue
        raise ScheduleValueError(f"Invalid deadline format: {value!r}")

    @staticmethod
    def _is_after(moment: datetime.datetime, deadline: datetime.datetime) -> bool:
        if moment.utcoffset() is not None or deadline.utcoffset() is not None:
            return moment.astimezone(_UTC) > deadline.astimezone(_UTC)
        return moment > deadline

    def do(self, job_func: Callable[..., Any], *args: Any, **kwargs: Any) -> "Job":
        """Bind a callable and register this job with its scheduler."""
        if self.scheduler is None:
            raise ScheduleError(
                "Unable to add job to schedule. Job is not associated with a scheduler"
            )
        bound_job = functools.partial(job_func, *args, **kwargs)
        functools.update_wrapper(bound_job, job_func)
        self._schedule_next_run()
        self.job_func = bound_job
        self.scheduler.jobs.append(self)
        return self

    def tag(self, *tags: Hashable) -> "Job":
        """Add the given hashable tags and return this job."""
        self.tags.update(set(tags))
        return self

    def _comparison_now(self) -> datetime.datetime:
        if self._next_run_utc is not None:
            return datetime.datetime.now(_UTC).astimezone(_UTC)
        return datetime.datetime.now()

    def _seconds_until_run(self) -> float:
        upcoming = self._comparison_time
        if upcoming is None:
            raise ScheduleError("Job has no next run")
        return (upcoming - self._comparison_now()).total_seconds()

    @property
    def should_run(self) -> bool:
        """Return whether the job is due at the current time."""
        return self._seconds_until_run() <= 0

    def run(self) -> Any:
        """Execute the callable and schedule its next run after success."""
        deadline = self.cancel_after
        if deadline is not None and self._is_after(self._comparison_now(), deadline):
            return CancelJob
        if self.job_func is None:
            raise ScheduleError("Job has no callable")
        logger.debug("Running job %s", self.job_func)
        result = self.job_func()
        self.last_run = datetime.datetime.now()
        self._schedule_next_run()
        deadline = self.cancel_after
        next_run = self._comparison_time
        if deadline is not None and next_run is not None and self._is_after(next_run, deadline):
            return CancelJob
        return result

    def _validate_weekday(self) -> None:
        if self.start_day is None:
            return
        if self.unit != "weeks":
            raise ScheduleValueError("Weekdays can only be used with weekly jobs")
        if self.start_day not in _WEEKDAYS:
            raise ScheduleValueError(f"Invalid weekday: {self.start_day!r}")
        self._validate_weekday_interval(self.start_day, self.latest)

    def _schedule_next_run(self) -> None:
        if self.unit is None or self.unit not in _TIME_UNITS:
            raise ScheduleValueError(f"Invalid time unit: {self.unit!r}")
        if self.interval <= 0:
            raise IntervalError("Interval must be positive")
        self._validate_weekday()

        interval = self.interval
        if self.latest is not None:
            if self.latest < interval:
                raise ScheduleError("The latest interval must be at least the minimum interval")
            interval = random.randint(interval, self.latest)
        period = datetime.timedelta(**{self.unit: interval})

        zone = self.at_time_zone
        if zone is None:
            now = datetime.datetime.now()
        else:
            now = datetime.datetime.now(zone).astimezone(zone)
        wall_now = now.replace(tzinfo=None)
        candidate = wall_now
        if self.start_day is not None:
            days_ahead = (_WEEKDAYS.index(self.start_day) - wall_now.weekday()) % 7
            candidate += datetime.timedelta(days=days_ahead)
        if self.at_time is not None:
            candidate = self._apply_wall_time(candidate, self.at_time)
        if interval != 1:
            candidate += period

        if zone is None:
            self.next_run = candidate if candidate > wall_now else candidate + period
            return

        now_utc = now.astimezone(_UTC)
        instant = _wall_time_as_utc(candidate, zone)
        while instant <= now_utc:
            candidate += period
            instant = _wall_time_as_utc(candidate, zone)
        self.next_run = instant.astimezone().replace(tzinfo=None)
        self._next_run_utc = instant

    def _apply_wall_time(self, candidate: datetime.datetime, at: datetime.time) -> datetime.datetime:
        if self.unit in ("days", "weeks"):
            return candidate.replace(hour=at.hour, minute=at.minute, second=at.second, microsecond=0)
        if self.unit == "hours":
            return candidate.replace(minute=at.minute, second=at.second, microsecond=0)
        return candidate.replace(second=at.second, microsecond=0)


def repeat(job: Job, *args: Any, **kwargs: Any) -> Callable[[_F], _F]:
    """Register a decorated function as a job and return it unchanged."""

    def register(function: _F) -> _F:
        job.do(function, *args, **kwargs)
        return function

    return register


def every(interval: int = 1) -> Job:
    """Create a job on the default scheduler."""
    return default_scheduler.every(interval)


def run_pending() -> None:
    """Run each due job on the default scheduler once."""
    default_scheduler.run_pending()


def run_all(delay_seconds: int = 0) -> None:
    """Run all jobs on the default scheduler."""
    default_scheduler.run_all(delay_seconds)


def get_jobs(tag: Optional[Hashable] = None) -> List[Job]:
    """Return jobs on the default scheduler, optionally filtered by tag."""
    return default_scheduler.get_jobs(tag)


def clear(tag: Optional[Hashable] = None) -> None:
    """Remove jobs from the default scheduler, optionally filtered by tag."""
    default_scheduler.clear(tag)


def cancel_job(job: Job) -> None:
    """Remove a job from the default scheduler if present."""
    default_scheduler.cancel_job(job)


def next_run(tag: Optional[Hashable] = None) -> Optional[datetime.datetime]:
    """Return the earliest next run on the default scheduler."""
    return default_scheduler.get_next_run(tag)


def idle_seconds() -> Optional[float]:
    """Return seconds until the next run on the default scheduler."""
    return default_scheduler.idle_seconds


default_scheduler = Scheduler()
jobs = default_scheduler.jobs
