"""Public API for the in-process scheduler and its shared job list."""
from typing import Optional

from .core import (
    CancelJob, IntervalError, Job, ScheduleError, Scheduler, ScheduleValueError, repeat,
)

__version__ = '1.0.0'
__all__ = [
    '__version__', 'CancelJob', 'IntervalError', 'Job', 'ScheduleError', 'Scheduler',
    'ScheduleValueError', 'cancel_job', 'clear', 'default_scheduler', 'every', 'get_jobs',
    'idle_seconds', 'jobs', 'next_run', 'repeat', 'run_all', 'run_pending',
]

default_scheduler = Scheduler()
jobs = default_scheduler.jobs
every = default_scheduler.every
run_pending = default_scheduler.run_pending
run_all = default_scheduler.run_all
get_jobs = default_scheduler.get_jobs
clear = default_scheduler.clear
cancel_job = default_scheduler.cancel_job
next_run = default_scheduler.get_next_run


def idle_seconds() -> Optional[float]:
    return default_scheduler.idle_seconds
