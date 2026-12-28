import contextlib
import datetime
from unittest import mock

import pytest

import schedule

_REAL_DATETIME = datetime.datetime


@contextlib.contextmanager
def mock_datetime(year, month, day, hour, minute, second=0):
    """Freeze ``datetime.datetime.now()`` and yield the frozen moment."""
    frozen = _REAL_DATETIME(year, month, day, hour, minute, second)

    class MockDate(_REAL_DATETIME):
        @classmethod
        def today(cls):
            return cls(year, month, day)

        @classmethod
        def now(cls, tz=None):
            moment = cls(year, month, day, hour, minute, second)
            if tz is not None:
                return moment.astimezone(tz)
            return moment

    with mock.patch("datetime.datetime", MockDate):
        yield MockDate(year, month, day, hour, minute, second)
    del frozen


def make_mock_job(name=None):
    job = mock.Mock()
    job.__name__ = name or "job"
    return job


@pytest.fixture(autouse=True)
def clean_default_scheduler():
    schedule.clear()
    yield
    schedule.clear()
