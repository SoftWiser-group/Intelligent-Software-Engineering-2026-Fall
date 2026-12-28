"""A lightweight, in-process task scheduler with a human-friendly API.

The public API is intentionally small.  A :class:`Scheduler` owns a list of
:class:`Job` objects, while the module-level helpers operate on a default
scheduler.  Jobs are configured with a builder-style interface::

    import schedule

    schedule.every(10).minutes.do(print, "hello")

    while True:
        schedule.run_pending()
        time.sleep(1)
"""

from __future__ import annotations

import datetime
import functools
import logging
import random
import re
import time
from collections.abc import Hashable
from typing import Any, Callable, List, Optional, Set, Union

__version__ = "1.2.2"

logger = logging.getLogger("schedule")

__all__ = [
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


class ScheduleError(Exception):
    """Base schedule exception."""


class ScheduleValueError(ScheduleError):
    """Base schedule value error."""


class IntervalError(ScheduleValueError):
    """An improper interval was used."""


class CancelJob:
    """Sentinel returned by a job to request that it be unscheduled.

    Both ``return CancelJob`` and ``return CancelJob()`` are supported.
    """


# Type aliases kept deliberately simple to remain compatible with Python 3.7.
JobFunc = Callable[..., Any]


class Scheduler:
    """Factory and registry for scheduled jobs.

    A scheduler is a lightweight in-process object.  It does not start a
    thread or a process; call :meth:`run_pending` from the application's own
    event loop to run jobs that have become due.
    """

    def __init__(self) -> None:
        self.jobs: List["Job"] = []

    def run_pending(self) -> None:
        """Run all jobs that are currently due.

        Missed runs are intentionally not caught up.  If a job is due more
        than once between calls, it runs only once.
        """

        now = datetime.datetime.now()
        for job in self.jobs[:]:
            if job.cancel_after is not None:
                deadline = _as_naive_or_matching(job.cancel_after, now)
                if now > deadline:
                    self.cancel_job(job)
                elif now == deadline and job.next_run is not None:
                    next_run = _as_naive_or_matching(job.next_run, now)
                    if next_run > deadline:
                        self.cancel_job(job)

        runnable_jobs = (job for job in self.jobs if job.should_run)
        for job in sorted(runnable_jobs):
            self._run_job(job)

    def run_all(self, delay_seconds: int = 0) -> None:
        """Run all jobs regardless of whether they are due.

        :param delay_seconds: Seconds to sleep between each executed job.
        """

        logger.debug(
            "Running *all* %i jobs with %is delay in between",
            len(self.jobs),
            delay_seconds,
        )
        for job in self.jobs[:]:
            self._run_job(job)
            time.sleep(delay_seconds)

    def get_jobs(self, tag: Optional[Hashable] = None) -> List["Job"]:
        """Return scheduled jobs, optionally filtered by *tag*."""

        if tag is None:
            return self.jobs[:]
        return [job for job in self.jobs if tag in job.tags]

    def clear(self, tag: Optional[Hashable] = None) -> None:
        """Delete all jobs, or all jobs carrying *tag*."""

        if tag is None:
            logger.debug("Deleting *all* jobs")
            del self.jobs[:]
        else:
            logger.debug('Deleting all jobs tagged "%s"', tag)
            self.jobs[:] = (job for job in self.jobs if tag not in job.tags)

    def cancel_job(self, job: "Job") -> None:
        """Delete a single scheduled job.

        Cancelling a job that is not registered is harmless.
        """

        try:
            logger.debug('Cancelling job "%s"', str(job))
            self.jobs.remove(job)
        except ValueError:
            logger.debug('Cancelling not-scheduled job "%s"', str(job))

    def every(self, interval: int = 1) -> "Job":
        """Create a new unconfigured job."""

        return Job(interval, self)

    def _run_job(self, job: "Job") -> None:
        ret = job.run()
        if isinstance(ret, CancelJob) or ret is CancelJob:
            self.cancel_job(job)
            return

        # A job whose next occurrence falls beyond its deadline must be
        # removed rather than left in the registry forever.
        if job.cancel_after is not None and job.next_run is not None:
            now = datetime.datetime.now()
            deadline = _as_naive_or_matching(job.cancel_after, now)
            next_run = _as_naive_or_matching(job.next_run, now)
            if next_run > deadline:
                self.cancel_job(job)

    def get_next_run(
        self, tag: Optional[Hashable] = None
    ) -> Optional[datetime.datetime]:
        """Return the earliest next-run time, or ``None`` without jobs."""

        if not self.jobs:
            return None
        jobs_filtered = self.get_jobs(tag)
        if not jobs_filtered:
            return None
        return min(jobs_filtered).next_run

    next_run = property(get_next_run)

    @property
    def idle_seconds(self) -> Optional[float]:
        """Seconds until the next run, or ``None`` if no job is scheduled."""

        next_run = self.next_run
        if next_run is None:
            return None
        if next_run.tzinfo is not None:
            now = datetime.datetime.now(next_run.tzinfo)
            if now.tzinfo is None:
                now = _localize(now, next_run.tzinfo)
        else:
            now = datetime.datetime.now()
        return (next_run - now).total_seconds()


def _as_naive_or_matching(
    value: datetime.datetime, reference: datetime.datetime
) -> datetime.datetime:
    """Make two datetimes comparable despite naive/aware differences.

    The scheduler normally keeps all datetimes in the same style.  This small
    helper guards against applications supplying an aware deadline while the
    rest of their code works with naive datetimes (and vice versa).
    """

    if value.tzinfo is None and reference.tzinfo is not None:
        return value.replace(tzinfo=reference.tzinfo)
    if value.tzinfo is not None and reference.tzinfo is None:
        return value.replace(tzinfo=None)
    return value


def _coerce_timezone(tz: Optional[Union[datetime.tzinfo, str]]) -> Optional[datetime.tzinfo]:
    """Return a tzinfo instance for a tzinfo object or timezone name.

    The public API accepts either an already-created ``tzinfo`` object (for
    example ``pytz.timezone("Europe/Berlin")``) or a timezone name such as
    ``"UTC"``.  ``pytz`` is used when available for consistency with the
    package's declared dependencies; the standard-library ``zoneinfo`` module
    is used as a fallback on Python 3.9+.
    """

    if tz is None or isinstance(tz, datetime.tzinfo):
        return tz
    if not isinstance(tz, str):
        raise TypeError("tz must be a tzinfo instance or a timezone name")

    try:
        import pytz

        try:
            return pytz.timezone(tz)
        except pytz.UnknownTimeZoneError as exc:
            raise ScheduleValueError("Unknown timezone: %s" % tz) from exc
    except ImportError:
        pass

    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    except ImportError as exc:
        raise ScheduleValueError(
            "Timezone names require pytz or Python 3.9+ zoneinfo support"
        ) from exc

    try:
        return ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ScheduleValueError("Unknown timezone: %s" % tz) from exc


def _localize(value: datetime.datetime, tz: Optional[datetime.tzinfo]) -> datetime.datetime:
    """Attach *tz* to a naive datetime, respecting pytz-style localizers."""

    if tz is None:
        return value
    if value.tzinfo is not None:
        return value.astimezone(tz)
    localize = getattr(tz, "localize", None)
    if callable(localize):
        return localize(value)
    return value.replace(tzinfo=tz)


class Job:
    """A periodic job.

    Jobs are usually created with :meth:`Scheduler.every`, configured through
    chainable methods, and finally registered with :meth:`do`.
    """

    _valid_units = ("seconds", "minutes", "hours", "days", "weeks")
    _valid_start_days = (
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    )
    _unit_at_time_allowed = ("minutes", "hours", "days", "weeks")

    def __init__(self, interval: int, scheduler: Optional[Scheduler] = None):
        if isinstance(interval, bool) or not isinstance(interval, int):
            raise IntervalError("Interval must be an integer")
        if interval < 1:
            raise IntervalError("Interval must be greater than 0")

        self.interval: int = interval
        self.latest: Optional[int] = None
        self.job_func: Optional[functools.partial[Any]] = None
        self.unit: Optional[str] = None
        self.at_time: Optional[datetime.time] = None
        self.at_time_zone: Optional[datetime.tzinfo] = None
        self.last_run: Optional[datetime.datetime] = None
        self.next_run: Optional[datetime.datetime] = None
        self.start_day: Optional[str] = None
        self.cancel_after: Optional[datetime.datetime] = None
        self.tags: Set[Hashable] = set()
        self.scheduler: Optional[Scheduler] = scheduler

    # ------------------------------------------------------------------
    # Unit configuration
    # ------------------------------------------------------------------
    @property
    def seconds(self) -> "Job":
        self.unit = "seconds"
        return self

    @property
    def minutes(self) -> "Job":
        self.unit = "minutes"
        return self

    @property
    def hours(self) -> "Job":
        self.unit = "hours"
        return self

    @property
    def days(self) -> "Job":
        self.unit = "days"
        return self

    @property
    def weeks(self) -> "Job":
        self.unit = "weeks"
        return self

    @property
    def second(self) -> "Job":
        return self.seconds

    @property
    def minute(self) -> "Job":
        if self.interval != 1:
            raise IntervalError(
                "Using .minute() is only supported for jobs scheduled every "
                "single minute; use .minutes instead."
            )
        return self.minutes

    @property
    def hour(self) -> "Job":
        if self.interval != 1:
            raise IntervalError(
                "Using .hour() is only supported for jobs scheduled every "
                "single hour; use .hours instead."
            )
        return self.hours

    @property
    def day(self) -> "Job":
        if self.interval != 1:
            raise IntervalError(
                "Using .day() is only supported for jobs scheduled every "
                "single day; use .days instead."
            )
        return self.days

    @property
    def week(self) -> "Job":
        if self.interval != 1:
            raise IntervalError(
                "Using .week() is only supported for jobs scheduled every "
                "single week; use .weeks instead."
            )
        return self.weeks

    def _weekday(self, name: str) -> "Job":
        if self.interval != 1:
            raise IntervalError(
                "Scheduling .%s() jobs is only allowed for weekly jobs. "
                "Using .%s() on a job scheduled to run every 2 or more "
                "weeks is not supported." % (name, name)
            )
        self.start_day = name
        return self.weeks

    @property
    def monday(self) -> "Job":
        return self._weekday("monday")

    @property
    def tuesday(self) -> "Job":
        return self._weekday("tuesday")

    @property
    def wednesday(self) -> "Job":
        return self._weekday("wednesday")

    @property
    def thursday(self) -> "Job":
        return self._weekday("thursday")

    @property
    def friday(self) -> "Job":
        return self._weekday("friday")

    @property
    def saturday(self) -> "Job":
        return self._weekday("saturday")

    @property
    def sunday(self) -> "Job":
        return self._weekday("sunday")

    # ------------------------------------------------------------------
    # Builder methods
    # ------------------------------------------------------------------
    def at(
        self,
        time_str: str,
        tz: Optional[Union[datetime.tzinfo, str]] = None,
    ) -> "Job":
        """Schedule the job at a particular wall-clock time.

        :param time_str: ``HH:MM`` or ``HH:MM:SS``.
        :param tz: Optional timezone, either a ``tzinfo`` instance or an IANA
            timezone name such as ``"UTC"`` or ``"Europe/Berlin"``.
        """

        if self.unit not in self._unit_at_time_allowed:
            raise ScheduleValueError(
                "Invalid unit: %s. Must be one of: %s"
                % (self.unit, ", ".join(self._unit_at_time_allowed))
            )
        if not isinstance(time_str, str):
            raise TypeError("at() should be passed a string")
        timezone = _coerce_timezone(tz)
        if self.unit == "weeks" and self.start_day is None:
            raise ScheduleValueError(
                "Cannot use at() with weekly jobs without a start day"
            )

        match = re.match(r"^([0-9]{2}):([0-9]{2})(:([0-9]{2}))?$", time_str)
        if match is None:
            raise ScheduleValueError("Invalid time format")

        hour = int(match.group(1))
        minute = int(match.group(2))
        second = int(match.group(4)) if match.group(4) is not None else 0
        if hour > 23 or minute > 59 or second > 59:
            raise ScheduleValueError("Invalid time format")

        self.at_time = datetime.time(hour, minute, second)
        self.at_time_zone = timezone
        return self

    def to(self, latest: int) -> "Job":
        """Randomize the interval between ``interval`` and *latest*.

        The range is inclusive.  Validity relative to ``interval`` is checked
        when the next run is calculated.
        """

        self.latest = latest
        return self

    def until(
        self,
        until: Union[datetime.datetime, datetime.date, datetime.time, datetime.timedelta, str],
    ) -> "Job":
        """Set a deadline after which the job will be unscheduled."""

        now = datetime.datetime.now()
        cancel_after: Optional[datetime.datetime]

        if isinstance(until, datetime.datetime):
            cancel_after = until
        elif isinstance(until, datetime.time):
            cancel_after = now.replace(
                hour=until.hour,
                minute=until.minute,
                second=until.second,
                microsecond=until.microsecond,
            )
            if until.tzinfo is not None:
                cancel_after = cancel_after.replace(tzinfo=until.tzinfo)
        elif isinstance(until, datetime.timedelta):
            cancel_after = now + until
        elif isinstance(until, str):
            cancel_after = self._parse_until_string(until, now)
        else:
            raise TypeError(
                "Invalid argument type: %s. Expected datetime, time, "
                "timedelta, or string." % type(until).__name__
            )

        reference = _as_naive_or_matching(cancel_after, now)
        if reference <= now:
            raise ScheduleValueError("The deadline has already passed")
        self.cancel_after = cancel_after
        return self

    @staticmethod
    def _parse_until_string(value: str, now: datetime.datetime) -> datetime.datetime:
        datetime_formats = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M")
        for fmt in datetime_formats:
            try:
                return datetime.datetime.strptime(value, fmt)
            except ValueError:
                pass

        time_formats = ("%H:%M:%S", "%H:%M")
        for fmt in time_formats:
            try:
                parsed_time = datetime.datetime.strptime(value, fmt).time()
            except ValueError:
                continue
            return now.replace(
                hour=parsed_time.hour,
                minute=parsed_time.minute,
                second=parsed_time.second,
                microsecond=0,
            )

        raise ScheduleValueError("Invalid deadline format: %s" % value)

    def tag(self, *tags: Hashable) -> "Job":
        """Attach one or more hashable tags to the job."""

        for tag in tags:
            if not isinstance(tag, Hashable):
                raise TypeError("Tags must be hashable")
            self.tags.add(tag)
        return self

    def do(self, job_func: JobFunc, *args: Any, **kwargs: Any) -> "Job":
        """Register *job_func* as the work performed by this job."""

        if not callable(job_func):
            raise ScheduleValueError("job_func must be callable")
        if self.scheduler is None:
            raise ScheduleError("This job has no scheduler attached")

        self.job_func = functools.partial(job_func, *args, **kwargs)
        try:
            functools.update_wrapper(self.job_func, job_func)
        except (AttributeError, TypeError):
            # Some callables (notably certain builtins) do not expose all of
            # the attributes expected by update_wrapper.  They are still
            # perfectly valid scheduled callables.
            pass

        self._schedule_next_run()
        self.scheduler.jobs.append(self)
        return self

    # ------------------------------------------------------------------
    # Runtime
    # ------------------------------------------------------------------
    @property
    def should_run(self) -> bool:
        """Whether the job is due now."""

        if self.next_run is None:
            return False
        now = datetime.datetime.now(self.at_time_zone)
        if self.at_time_zone is not None and now.tzinfo is None:
            now = _localize(now, self.at_time_zone)
        if self.cancel_after is not None:
            deadline = _as_naive_or_matching(self.cancel_after, now)
            if now > deadline:
                return False
        next_run = _as_naive_or_matching(self.next_run, now)
        return next_run <= now

    def run(self) -> Any:
        """Execute the job and calculate its next run time."""

        if self.job_func is None:
            raise ScheduleError("Job has no function to run")
        ret = self.job_func()
        self.last_run = datetime.datetime.now(self.at_time_zone)
        if self.at_time_zone is not None and self.last_run.tzinfo is None:
            self.last_run = _localize(self.last_run, self.at_time_zone)
        self._schedule_next_run()
        return ret

    def __lt__(self, other: "Job") -> bool:
        assert self.next_run is not None, "must run _schedule_next_run before"
        assert other.next_run is not None, "must run _schedule_next_run before"
        return self.next_run < other.next_run

    def __repr__(self) -> str:
        func = self.job_func
        if func is not None:
            function_name = getattr(func, "__name__", repr(func))
        else:
            function_name = "None"
        return "<Job (unit=%s, interval=%s, next_run=%s, func=%s)>" % (
            self.unit,
            self.interval,
            self.next_run,
            function_name,
        )

    # ------------------------------------------------------------------
    # Scheduling calculations
    # ------------------------------------------------------------------
    def _schedule_next_run(self) -> None:
        """Compute and store the job's next run time."""

        if self.unit not in self._valid_units:
            raise ScheduleValueError(
                "Invalid unit: %s. Must be one of: %s"
                % (self.unit, ", ".join(self._valid_units))
            )

        if self.latest is not None:
            if self.latest < self.interval:
                raise ScheduleError(
                    "`latest` must be greater than or equal to `interval`"
                )
            interval = random.randint(self.interval, self.latest)
        else:
            interval = self.interval

        if self.start_day is not None:
            if self.unit != "weeks":
                raise ScheduleValueError("`start_day` requires unit 'weeks'")
            if self.start_day not in self._valid_start_days:
                raise ScheduleValueError(
                    "`start_day` must be one of: %s"
                    % ", ".join(self._valid_start_days)
                )
        if self.unit == "weeks" and self.at_time is not None and self.start_day is None:
            raise ScheduleValueError(
                "Cannot use at() with weekly jobs without a start day"
            )

        now = datetime.datetime.now(self.at_time_zone)
        if self.at_time_zone is not None and now.tzinfo is None:
            now = _localize(now, self.at_time_zone)

        next_run: datetime.datetime
        if self.start_day is not None:
            next_run = self._next_weekday(now, self.start_day)
            if self.at_time is not None:
                next_run = self._replace_wall_time(next_run)
                if next_run <= now:
                    next_run = self._add_interval(next_run, weeks=interval)
            elif next_run <= now:
                next_run = self._add_interval(next_run, weeks=interval)
        elif self.unit == "weeks":
            next_run = self._add_interval(now, weeks=interval)
            if self.at_time is not None:
                next_run = self._replace_wall_time(next_run)
                if next_run <= now:
                    next_run = self._add_interval(next_run, weeks=interval)
        elif self.unit == "days":
            next_run = self._add_interval(now, days=interval)
            if self.at_time is not None:
                next_run = self._replace_wall_time(next_run)
        elif self.unit == "hours":
            next_run = self._add_interval(now, hours=interval)
            if self.at_time is not None:
                next_run = self._relocalize(
                    next_run.replace(
                        minute=self.at_time.minute,
                        second=self.at_time.second,
                        microsecond=0,
                    )
                )
        elif self.unit == "minutes":
            next_run = self._add_interval(now, minutes=interval)
            if self.at_time is not None:
                next_run = self._relocalize(
                    next_run.replace(
                        second=self.at_time.second,
                        microsecond=0,
                    )
                )
        else:  # seconds
            next_run = self._add_interval(now, seconds=interval)

        self.next_run = next_run

    def _next_weekday(
        self, reference: datetime.datetime, start_day: str
    ) -> datetime.datetime:
        target_weekday = self._valid_start_days.index(start_day)
        days_ahead = target_weekday - reference.weekday()
        if days_ahead < 0:
            days_ahead += 7
        return self._add_interval(reference, days=days_ahead)

    def _add_interval(
        self, value: datetime.datetime, **delta: int
    ) -> datetime.datetime:
        """Add a wall-clock interval and re-localize the result.

        Adding a timedelta to a ``pytz``-localized datetime keeps the old UTC
        offset.  That is wrong after a DST transition.  Keep the wall-clock
        arithmetic, but strip the old offset and localize the resulting date
        anew so the target carries the offset that is valid on that date.
        """

        result = value + datetime.timedelta(**delta)
        return self._relocalize(result)

    def _relocalize(self, value: datetime.datetime) -> datetime.datetime:
        if self.at_time_zone is None:
            return value
        return _localize(value.replace(tzinfo=None), self.at_time_zone)

    def _replace_wall_time(self, value: datetime.datetime) -> datetime.datetime:
        assert self.at_time is not None
        naive = value.replace(
            hour=self.at_time.hour,
            minute=self.at_time.minute,
            second=self.at_time.second,
            microsecond=0,
        )
        if self.at_time_zone is not None:
            # Re-localize after replacing the wall-clock fields so that DST
            # transitions get the correct offset for the target date.
            naive = naive.replace(tzinfo=None)
            return _localize(naive, self.at_time_zone)
        return naive


def every(interval: int = 1) -> Job:
    """Schedule a new periodic job using the default scheduler."""

    return default_scheduler.every(interval)


def repeat(job: Job, *args: Any, **kwargs: Any) -> Callable[[JobFunc], JobFunc]:
    """Decorator that registers a function on an already created *job*."""

    def _schedule_decorator(decorated_function: JobFunc) -> JobFunc:
        job.do(decorated_function, *args, **kwargs)
        return decorated_function

    return _schedule_decorator


default_scheduler = Scheduler()
# Keep the module-level name pointing at the same list object.  Calls to
# clear(), cancel_job(), and every().do() mutate that list in place.
jobs = default_scheduler.jobs


def run_pending() -> None:
    """Run due jobs on the default scheduler."""

    default_scheduler.run_pending()


def run_all(delay_seconds: int = 0) -> None:
    """Run every job on the default scheduler immediately."""

    default_scheduler.run_all(delay_seconds)


def get_jobs(tag: Optional[Hashable] = None) -> List[Job]:
    """Return jobs from the default scheduler, optionally by tag."""

    return default_scheduler.get_jobs(tag)


def clear(tag: Optional[Hashable] = None) -> None:
    """Remove jobs from the default scheduler."""

    default_scheduler.clear(tag)


def cancel_job(job: Job) -> None:
    """Cancel a job on the default scheduler."""

    default_scheduler.cancel_job(job)


def next_run() -> Optional[datetime.datetime]:
    """Return the earliest next-run time on the default scheduler."""

    return default_scheduler.next_run


def idle_seconds() -> Optional[float]:
    """Return seconds until the default scheduler's next run."""

    return default_scheduler.idle_seconds
