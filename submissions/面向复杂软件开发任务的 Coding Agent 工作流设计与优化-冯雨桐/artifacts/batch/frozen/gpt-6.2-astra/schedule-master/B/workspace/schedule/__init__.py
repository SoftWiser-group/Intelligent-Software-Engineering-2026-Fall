"""Create periodic jobs on the shared scheduler or on a Scheduler of your own."""
from .core import (
    CancelJob,
    IntervalError,
    Job,
    ScheduleError,
    Scheduler,
    ScheduleValueError,
    repeat,
)

__version__ = "0.1.0"
default_scheduler = Scheduler()
every = default_scheduler.every
jobs = default_scheduler.jobs
run_pending = default_scheduler.run_pending
run_all = default_scheduler.run_all
get_jobs = default_scheduler.get_jobs
clear = default_scheduler.clear
cancel_job = default_scheduler.cancel_job
next_run = default_scheduler.get_next_run


def idle_seconds():
    """Seconds until the default scheduler's next job, or None when empty."""
    return default_scheduler.idle_seconds

__all__ = [
    "CancelJob", "IntervalError", "Job", "ScheduleError", "ScheduleValueError",
    "Scheduler", "__version__", "default_scheduler", "every", "jobs", "repeat",
    "run_pending", "run_all", "get_jobs", "clear", "cancel_job", "next_run",
    "idle_seconds",
]
