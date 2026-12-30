"""Date helpers."""
from __future__ import annotations

import calendar
from datetime import date


def parse_date(text):
    year, month, day = (int(part) for part in text.split("-"))
    return date(year, month, day)


def add_months(day, months):
    total = day.year * 12 + (day.month - 1) + months
    year, month = divmod(total, 12)
    month += 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def month_range(start, end):
    """First day of every month touched by [start, end], inclusive."""
    if start > end:
        raise ValueError("start must not be after end")
    current = date(start.year, start.month, 1)
    last = date(end.year, end.month, 1)
    out = []
    while current <= last:
        out.append(current)
        current = add_months(current, 1)
    return out


def is_weekend(day):
    return day.weekday() >= 5
