#!/usr/bin/env python3
"""Build the controlled benchmark used by the verification-cost experiment.

Creates a small Python library (faultlib) with a test suite of ~134 library
tests plus 500 unrelated slow regression tests, then eight task variants, each
with exactly one injected defect and a hidden acceptance test. Every variant is
its own git repository so the plugin can diff edits.

The eight defects are deliberately heterogeneous: guard removal (t1), boundary
condition (t2), off-by-one comparison (t3), cross-file counting (t4), multi-line
function body (t5), callee behavior reached through a caller (t6), API
signature change with an unsynchronised caller (t7), and a module-level cache
keyed too coarsely (t8).

Usage: .venv/bin/python bench/make_bench.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
HIDDEN = ROOT / "hidden"

CALC = '''"""Numeric helpers."""
from __future__ import annotations

import math


def mean(values):
    """Arithmetic mean; an empty sequence has mean 0.0 by contract."""
    if not values:
        return 0.0
    return sum(values) / len(values)


def median(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def stdev(values):
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def percentile(values, p):
    if not values:
        return 0.0
    if not 0 <= p <= 100:
        raise ValueError("p must be within 0..100")
    ordered = sorted(values)
    k = (len(ordered) - 1) * (p / 100.0)
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return float(ordered[int(k)])
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def clamp(value, low, high):
    if low > high:
        raise ValueError("low must not exceed high")
    return max(low, min(high, value))
'''

TEXT = '''"""Text helpers."""
from __future__ import annotations

import re


def normalize_ws(text):
    return " ".join(text.split())


def slugify(text):
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return cleaned or "untitled"


def truncate(text, limit):
    if limit < 0:
        raise ValueError("limit must be >= 0")
    if len(text) <= limit:
        return text
    if limit <= 3:
        return text[:limit]
    return text[: limit - 3].rstrip() + "..."


def wordwrap(text, width):
    if width <= 0:
        raise ValueError("width must be positive")
    words = text.split()
    lines, current = [], ""
    for word in words:
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines
'''

DATES = '''"""Date helpers."""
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
'''

API = '''"""Tiny pagination and URL helpers."""
from __future__ import annotations

from urllib.parse import urlencode


def paginate(items, page, size):
    if page < 1 or size < 1:
        raise ValueError("page and size must be >= 1")
    start = (page - 1) * size
    return list(items[start:start + size])


def validate_query(query):
    query = (query or "").strip()
    if len(query) < 2:
        raise ValueError("query too short")
    if len(query) > 64:
        raise ValueError("query too long")
    return query


def build_url(base, params):
    if not base.startswith(("http://", "https://")):
        raise ValueError("base must be http(s)")
    clean = {key: value for key, value in (params or {}).items() if value is not None}
    return base + ("?" + urlencode(sorted(clean.items())) if clean else "")
'''

IO_UTILS = '''"""Filesystem helpers."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def ensure_dir(path):
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def atomic_write(path, text):
    target = Path(path)
    ensure_dir(target.parent)
    fd, tmp = tempfile.mkstemp(dir=str(target.parent), prefix=target.name, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.replace(tmp, target)
    return target


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
'''

REPORT = '''"""Report helpers."""
from __future__ import annotations


def summarize(rows):
    total = len(rows)
    failed = sum(1 for r in rows if r.get("status") == "failed")
    skipped = sum(1 for r in rows if r.get("status") == "skipped")
    passed = total - failed - skipped
    return {"total": total, "passed": passed, "failed": failed, "skipped": skipped}


def ratio(part, whole):
    if whole <= 0:
        return 0.0
    return part / whole
'''

CLI = '''"""Command line entry point."""
from __future__ import annotations

import argparse


def build_parser():
    parser = argparse.ArgumentParser(prog="faultlib")
    parser.add_argument("--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    mean_cmd = sub.add_parser("mean")
    mean_cmd.add_argument("values", nargs="+", type=float)
    slug_cmd = sub.add_parser("slug")
    slug_cmd.add_argument("text")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "mean":
        from .calc import mean
        return mean(args.values)
    from .text import slugify
    return slugify(args.text)
'''

STATS = '''"""Windowed statistics helpers."""
from __future__ import annotations


def moving_average(values, window):
    """Mean of every full window; empty when the window exceeds the input."""
    if window < 1:
        raise ValueError("window must be >= 1")
    if window > len(values):
        return []
    out = []
    total = float(sum(values[:window]))
    for index in range(window, len(values) + 1):
        out.append(total / window)
        if index < len(values):
            total += values[index] - values[index - window]
    return out


def normalize_scores(values):
    """Min-max normalize to [0, 1]; a constant sequence maps to zeros."""
    if not values:
        return []
    low, high = min(values), max(values)
    if high == low:
        return [0.0 for _ in values]
    span = high - low
    return [(value - low) / span for value in values]
'''

TAX = '''"""Tax and discount rules."""
from __future__ import annotations

RATES = {"DE": 0.19, "US": 0.07, "JP": 0.10}


def rate_for(country):
    try:
        return RATES[country]
    except KeyError:
        raise ValueError(f"unknown country: {country}")


def apply_tax(amount, country):
    if amount < 0:
        raise ValueError("amount must be >= 0")
    return round(amount * (1.0 + rate_for(country)), 2)


def apply_discount(amount, percent, member=False):
    if not 0 <= percent <= 100:
        raise ValueError("percent must be within 0..100")
    if amount < 0:
        raise ValueError("amount must be >= 0")
    factor = 1.0 - percent / 100.0
    if member:
        factor -= 0.05
    return round(amount * factor, 2)
'''

INVOICE = '''"""Invoice totals composed from tax and money helpers."""
from __future__ import annotations

from .tax import apply_discount, apply_tax


def line_total(amount, country, percent=0, member=False):
    net = apply_discount(amount, percent, member=member)
    return apply_tax(net, country)


def invoice_total(lines):
    total = 0.0
    for line in lines:
        total += line_total(line["amount"], line["country"],
                            line.get("percent", 0), line.get("member", False))
    return round(total, 2)
'''

MONEY = '''"""Money formatting helpers."""
from __future__ import annotations


def format_price(value, *, currency="USD"):
    if value < 0:
        raise ValueError("value must be >= 0")
    return f"{value:.2f} {currency}"


def round_money(value):
    return round(value + 1e-9, 2)
'''

RECEIPT = '''"""Receipt rendering (a call site of the money API)."""
from __future__ import annotations

from .money import format_price


def line_item(name, price, currency="USD"):
    return f"{name}: {format_price(price, currency=currency)}"


def receipt_total(prices, currency="USD"):
    return format_price(sum(prices), currency=currency)


def discount_line(original, paid, currency="USD"):
    saved = original - paid
    return f"saved {format_price(saved, currency=currency)}"
'''

CACHE = '''"""Small module-level cache for parsed durations."""
from __future__ import annotations

_CACHE: dict[tuple[str, str], float] = {}
_FACTORS = {"s": 1.0, "m": 60.0, "h": 3600.0}


def parse_duration(text, unit="s"):
    """Parse a numeric duration with a unit into seconds; results are cached."""
    if unit not in _FACTORS:
        raise ValueError(f"unknown unit: {unit}")
    key = (text, unit)
    if key in _CACHE:
        return _CACHE[key]
    amount = float(text)
    if amount < 0:
        raise ValueError("duration must be >= 0")
    value = amount * _FACTORS[unit]
    _CACHE[key] = value
    return value


def clear_cache():
    _CACHE.clear()
'''

TEST_CALC = '''import pytest

from faultlib.calc import clamp, mean, median, percentile, stdev


@pytest.mark.parametrize(
    "values,expected",
    [([], 0.0), ([5], 5.0), ([-1, 1], 0.0), ([1, 2, 3], 2.0), ([2, 4, 6, 8], 5.0),
     ([0.5, 1.5], 1.0), ([10], 10.0), ([-2, -4], -3.0)],
)
def test_mean(values, expected):
    assert mean(values) == pytest.approx(expected)


@pytest.mark.parametrize(
    "values,expected",
    [([], 0.0), ([3], 3.0), ([1, 9], 5.0), ([1, 2, 3], 2.0), ([4, 1, 3, 2], 2.5)],
)
def test_median(values, expected):
    assert median(values) == pytest.approx(expected)


@pytest.mark.parametrize(
    "values,expected",
    [([], 0.0), ([7], 0.0), ([2, 4, 4, 4, 5, 5, 7, 9], 2.13809)],
)
def test_stdev(values, expected):
    assert stdev(values) == pytest.approx(expected, abs=1e-4)


@pytest.mark.parametrize(
    "values,p,expected",
    [([], 50, 0.0), ([1, 2, 3, 4], 50, 2.5), ([1, 2, 3, 4], 0, 1.0), ([1, 2, 3, 4], 100, 4.0)],
)
def test_percentile(values, p, expected):
    assert percentile(values, p) == pytest.approx(expected)


@pytest.mark.parametrize(
    "value,low,high,expected",
    [(5, 0, 10, 5), (-1, 0, 10, 0), (11, 0, 10, 10), (3.5, 3.5, 3.5, 3.5)],
)
def test_clamp(value, low, high, expected):
    assert clamp(value, low, high) == expected


def test_percentile_rejects_out_of_range():
    with pytest.raises(ValueError):
        percentile([1, 2], 101)


def test_clamp_rejects_inverted_bounds():
    with pytest.raises(ValueError):
        clamp(1, 5, 2)
'''

TEST_TEXT = '''import pytest

from faultlib.text import normalize_ws, slugify, truncate, wordwrap


@pytest.mark.parametrize(
    "raw,expected",
    [("Hello World", "hello-world"), ("  A  B  ", "a-b"), ("C++ & Rust", "c-rust"),
     ("---", "untitled"), ("Ünïcode", "n-code"), ("v1.2.3", "v1-2-3")],
)
def test_slugify(raw, expected):
    assert slugify(raw) == expected


@pytest.mark.parametrize(
    "text,limit,expected",
    [("abcdef", 3, "abc"), ("abcdef", 6, "abcdef"), ("abcdef", 5, "ab..."),
     ("abcdef", 0, ""), ("hello", 100, "hello")],
)
def test_truncate(text, limit, expected):
    assert truncate(text, limit) == expected


@pytest.mark.parametrize(
    "text,width,expected",
    [("a b c", 3, ["a b", "c"]), ("one", 10, ["one"]), ("", 5, [])],
)
def test_wordwrap(text, width, expected):
    assert wordwrap(text, width) == expected


@pytest.mark.parametrize("raw,expected", [("  a\\n\\tb ", "a b"), ("", "")])
def test_normalize_ws(raw, expected):
    assert normalize_ws(raw) == expected


def test_truncate_rejects_negative():
    with pytest.raises(ValueError):
        truncate("x", -1)


def test_wordwrap_rejects_zero_width():
    with pytest.raises(ValueError):
        wordwrap("x", 0)
'''

TEST_DATES = '''from datetime import date

import pytest

from faultlib.dates import add_months, is_weekend, month_range, parse_date


@pytest.mark.parametrize(
    "text,expected",
    [("2024-01-31", date(2024, 1, 31)), ("1999-12-01", date(1999, 12, 1)), ("2025-06-15", date(2025, 6, 15))],
)
def test_parse_date(text, expected):
    assert parse_date(text) == expected


@pytest.mark.parametrize(
    "day,months,expected",
    [(date(2024, 1, 31), 1, date(2024, 2, 29)), (date(2024, 1, 15), 13, date(2025, 2, 15)),
     (date(2024, 3, 31), -1, date(2024, 2, 29)), (date(2023, 12, 31), 2, date(2024, 2, 29)),
     (date(2024, 5, 1), 0, date(2024, 5, 1))],
)
def test_add_months(day, months, expected):
    assert add_months(day, months) == expected


@pytest.mark.parametrize(
    "start,end,expected",
    [
        (date(2024, 11, 15), date(2025, 2, 3), [date(2024, 11, 1), date(2024, 12, 1), date(2025, 1, 1), date(2025, 2, 1)]),
        (date(2025, 1, 1), date(2025, 1, 31), [date(2025, 1, 1)]),
        (date(2024, 12, 15), date(2024, 12, 20), [date(2024, 12, 1)]),
        (date(2023, 11, 1), date(2024, 3, 1), [date(2023, 11, 1), date(2023, 12, 1), date(2024, 1, 1), date(2024, 2, 1), date(2024, 3, 1)]),
    ],
)
def test_month_range_is_inclusive(start, end, expected):
    assert month_range(start, end) == expected


@pytest.mark.parametrize("day,expected", [(date(2024, 6, 1), True), (date(2024, 6, 3), False)])
def test_is_weekend(day, expected):
    assert is_weekend(day) is expected


def test_month_range_rejects_reverse():
    with pytest.raises(ValueError):
        month_range(date(2025, 1, 1), date(2024, 1, 1))
'''

TEST_API = '''import pytest

from faultlib.api import build_url, paginate, validate_query


@pytest.mark.parametrize(
    "items,page,size,expected",
    [([1, 2, 3, 4, 5], 1, 2, [1, 2]), ([1, 2, 3, 4, 5], 2, 2, [3, 4]),
     ([1, 2, 3, 4, 5], 3, 2, [5]), ([1, 2, 3, 4], 2, 2, [3, 4]),
     ([], 1, 5, []), ([1, 2, 3], 1, 10, [1, 2, 3])],
)
def test_paginate(items, page, size, expected):
    assert paginate(items, page, size) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [("  hello ", "hello"), ("ab", "ab"), ("x" * 64, "x" * 64), ("  a b  ", "a b")],
)
def test_validate_query(raw, expected):
    assert validate_query(raw) == expected


@pytest.mark.parametrize(
    "base,params,expected",
    [("https://x.test/a", {"b": 2, "a": 1}, "https://x.test/a?a=1&b=2"),
     ("https://x.test/a", {"a": None}, "https://x.test/a"),
     ("http://x.test", {}, "http://x.test"), ("https://x.test", {"q": "a b"}, "https://x.test?q=a+b")],
)
def test_build_url(base, params, expected):
    assert build_url(base, params) == expected


def test_paginate_rejects_zero_page():
    with pytest.raises(ValueError):
        paginate([1], 0, 1)


def test_validate_query_rejects_short():
    with pytest.raises(ValueError):
        validate_query("a")
'''

TEST_IO = '''import json

from faultlib.io_utils import atomic_write, ensure_dir, read_json


def test_ensure_dir_creates_nested(tmp_path):
    target = ensure_dir(tmp_path / "a" / "b")
    assert target.is_dir()


def test_atomic_write_roundtrip(tmp_path):
    path = atomic_write(tmp_path / "x" / "f.txt", "hello")
    assert path.read_text() == "hello"


def test_atomic_write_replaces(tmp_path):
    path = tmp_path / "f.txt"
    atomic_write(path, "one")
    atomic_write(path, "two")
    assert path.read_text() == "two"


def test_read_json(tmp_path):
    path = tmp_path / "d.json"
    path.write_text(json.dumps({"a": 1}))
    assert read_json(path) == {"a": 1}


def test_atomic_write_keeps_no_tmp(tmp_path):
    atomic_write(tmp_path / "f.txt", "x")
    assert [p.name for p in tmp_path.iterdir()] == ["f.txt"]
'''

TEST_CLI = '''import pytest

from faultlib.cli import main


@pytest.mark.parametrize("argv,expected", [(["mean", "1", "2", "3"], 2.0), (["mean", "4"], 4.0)])
def test_cli_mean(argv, expected):
    assert main(argv) == pytest.approx(expected)


@pytest.mark.parametrize("argv,expected", [(["slug", "Hello World"], "hello-world"), (["slug", "A B"], "a-b")])
def test_cli_slug(argv, expected):
    assert main(argv) == expected


def test_cli_requires_command():
    with pytest.raises(SystemExit):
        main([])
'''

TEST_REPORT = '''import pytest

from faultlib.report import ratio, summarize


def test_empty_rows():
    assert summarize([]) == {"total": 0, "passed": 0, "failed": 0, "skipped": 0}


@pytest.mark.parametrize(
    "rows,passed,failed,skipped",
    [
        ([{"status": "passed"}], 1, 0, 0),
        ([{"status": "failed"}], 0, 1, 0),
        ([{"status": "skipped"}], 0, 0, 1),
        ([{"status": "passed"}, {"status": "failed"}, {"status": "skipped"}], 1, 1, 1),
        ([{"status": "skipped"}, {"status": "skipped"}], 0, 0, 2),
    ],
)
def test_counts_do_not_overlap(rows, passed, failed, skipped):
    out = summarize(rows)
    assert (out["passed"], out["failed"], out["skipped"]) == (passed, failed, skipped)


@pytest.mark.parametrize("part,whole,expected", [(1, 4, 0.25), (0, 5, 0.0), (5, 0, 0.0)])
def test_ratio(part, whole, expected):
    assert ratio(part, whole) == pytest.approx(expected)
'''

TEST_STATS = '''import pytest

from faultlib.stats import moving_average, normalize_scores


@pytest.mark.parametrize(
    "values,window,expected",
    [([1, 2, 3, 4, 5], 2, [1.5, 2.5, 3.5, 4.5]),
     ([2, 4, 6, 8], 2, [3.0, 5.0, 7.0]),
     ([1, 2, 3], 3, [2.0]),
     ([5], 1, [5.0]),
     ([1, 2], 3, [])],
)
def test_moving_average(values, window, expected):
    assert moving_average(values, window) == pytest.approx(expected)


def test_moving_average_rejects_zero_window():
    with pytest.raises(ValueError):
        moving_average([1, 2], 0)


@pytest.mark.parametrize(
    "values,expected",
    [([1, 2, 3], [0.0, 0.5, 1.0]), ([5, 5], [0.0, 0.0]), ([-2, 2], [0.0, 1.0])],
)
def test_normalize_scores(values, expected):
    assert normalize_scores(values) == pytest.approx(expected)


def test_normalize_scores_empty():
    assert normalize_scores([]) == []
'''

TEST_TAX = '''import pytest

from faultlib.tax import apply_discount, apply_tax, rate_for


@pytest.mark.parametrize(
    "amount,country,expected",
    [(100, "DE", 119.0), (100, "US", 107.0), (50, "JP", 55.0)],
)
def test_apply_tax(amount, country, expected):
    assert apply_tax(amount, country) == pytest.approx(expected)


def test_apply_tax_rejects_negative():
    with pytest.raises(ValueError):
        apply_tax(-1, "DE")


@pytest.mark.parametrize(
    "amount,percent,expected",
    [(100, 10, 90.0), (200, 25, 150.0), (80, 0, 80.0)],
)
def test_apply_discount_without_membership(amount, percent, expected):
    assert apply_discount(amount, percent) == pytest.approx(expected)


def test_apply_discount_rejects_bad_percent():
    with pytest.raises(ValueError):
        apply_discount(100, 101)


def test_unknown_country():
    with pytest.raises(ValueError):
        rate_for("XX")
'''

TEST_INVOICE = '''import pytest

from faultlib.invoice import invoice_total, line_total


def test_line_total_without_discount():
    assert line_total(100, "DE") == pytest.approx(119.0)


def test_member_discount_stacks():
    assert line_total(100, "DE", percent=10, member=True) == pytest.approx(101.15)


def test_invoice_total_mixed_lines():
    lines = [
        {"amount": 100, "country": "DE"},
        {"amount": 100, "country": "US", "percent": 20, "member": True},
    ]
    assert invoice_total(lines) == pytest.approx(199.25)
'''

TEST_MONEY = '''import pytest

from faultlib.money import format_price, round_money


@pytest.mark.parametrize(
    "value,currency,expected",
    [(12, "USD", "12.00 USD"), (12.5, "EUR", "12.50 EUR"), (0, "JPY", "0.00 JPY")],
)
def test_format_price(value, currency, expected):
    assert format_price(value, currency=currency) == expected


def test_format_price_default_currency():
    assert format_price(3) == "3.00 USD"


def test_format_price_rejects_negative():
    with pytest.raises(ValueError):
        format_price(-1)


@pytest.mark.parametrize("value,expected", [(1.005, 1.01), (2.344, 2.34), (10, 10.0)])
def test_round_money(value, expected):
    assert round_money(value) == expected
'''

TEST_RECEIPT = '''import pytest

from faultlib.receipt import discount_line, line_item, receipt_total


def test_line_item():
    assert line_item("Coffee", 3.5) == "Coffee: 3.50 USD"


def test_line_item_currency():
    assert line_item("Tea", 2, currency="EUR") == "Tea: 2.00 EUR"


def test_receipt_total():
    assert receipt_total([1.25, 2.75], currency="USD") == "4.00 USD"


def test_discount_line():
    assert discount_line(10, 7.5, currency="EUR") == "saved 2.50 EUR"
'''

TEST_CACHE = '''import pytest

from faultlib.cache import clear_cache, parse_duration


def test_parse_seconds():
    clear_cache()
    assert parse_duration("5", "s") == 5.0


def test_parse_minutes():
    clear_cache()
    assert parse_duration("5", "m") == 300.0


def test_same_text_keeps_units_apart():
    clear_cache()
    assert parse_duration("5", "s") == 5.0
    assert parse_duration("5", "m") == 300.0


def test_same_text_hours_after_seconds():
    clear_cache()
    assert parse_duration("2", "s") == 2.0
    assert parse_duration("2", "h") == 7200.0


def test_unknown_unit_rejected():
    clear_cache()
    with pytest.raises(ValueError):
        parse_duration("5", "days")


def test_negative_rejected():
    clear_cache()
    with pytest.raises(ValueError):
        parse_duration("-1", "s")
'''

TEST_HEAVY = '''"""Broad, slow regression matrix unrelated to the injected defects.

These 500 cases exercise no library code, so coverage-based selection never
picks them -- they model the "full suite" cost a real repository pays on every
verification run.
"""
import pytest


@pytest.mark.parametrize("seed", range(400))
def test_checksum_matrix(seed):
    total = 0
    for i in range(250_000):
        total = (total + i * seed) % 1_000_003
    assert total >= 0


@pytest.mark.parametrize("n", range(100))
def test_string_matrix(n):
    text = ("ab" * 500)[: n * 10]
    assert len(text) == n * 10
'''

TASK1_ISSUE = """# Issue: mean() crashes on an empty sequence

`faultlib.calc.mean([])` raises `ZeroDivisionError`, but the documented contract
(and the existing test suite) says an empty sequence has mean `0.0`.

Fix the implementation. Do not change the tests. Keep the fix minimal.
"""

TASK2_ISSUE = """# Issue: month_range() drops the last month

`faultlib.dates.month_range(start, end)` is documented as returning the first day
of every month touched by `[start, end]`, inclusive. For example
`month_range(date(2024, 11, 15), date(2025, 2, 3))` must include
`2025-02-01`, but the last month is missing.

Fix the implementation. Do not change the tests. Keep the fix minimal.
"""

HIDDEN_T1 = '''from faultlib.calc import mean


def test_empty_is_zero():
    assert mean([]) == 0.0


def test_single_value():
    assert mean([5]) == 5.0


def test_symmetric():
    assert mean([-1, 1]) == 0.0
'''

HIDDEN_T2 = '''from datetime import date

from faultlib.dates import month_range


def test_cross_year_inclusive():
    assert month_range(date(2024, 11, 15), date(2025, 2, 3)) == [
        date(2024, 11, 1), date(2024, 12, 1), date(2025, 1, 1), date(2025, 2, 1)
    ]


def test_single_month():
    assert month_range(date(2025, 1, 1), date(2025, 1, 31)) == [date(2025, 1, 1)]


def test_equal_endpoints():
    assert month_range(date(2024, 12, 20), date(2024, 12, 20)) == [date(2024, 12, 1)]
'''

FILES = {
    "pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = [\"tests\"]\naddopts = \"-ra\"\n",
    "faultlib/__init__.py": '"""faultlib: a small library used as an agent benchmark."""\n',
    "faultlib/calc.py": CALC,
    "faultlib/text.py": TEXT,
    "faultlib/dates.py": DATES,
    "faultlib/api.py": API,
    "faultlib/io_utils.py": IO_UTILS,
    "faultlib/cli.py": CLI,
    "tests/test_calc.py": TEST_CALC,
    "tests/test_text.py": TEST_TEXT,
    "tests/test_dates.py": TEST_DATES,
    "tests/test_api.py": TEST_API,
    "tests/test_io.py": TEST_IO,
    "tests/test_cli.py": TEST_CLI,
    "faultlib/report.py": REPORT,
    "faultlib/stats.py": STATS,
    "faultlib/tax.py": TAX,
    "faultlib/invoice.py": INVOICE,
    "faultlib/money.py": MONEY,
    "faultlib/receipt.py": RECEIPT,
    "faultlib/cache.py": CACHE,
    "tests/test_reporting.py": TEST_REPORT,
    "tests/test_stats.py": TEST_STATS,
    "tests/test_tax.py": TEST_TAX,
    "tests/test_invoice.py": TEST_INVOICE,
    "tests/test_money.py": TEST_MONEY,
    "tests/test_receipt.py": TEST_RECEIPT,
    "tests/test_cache.py": TEST_CACHE,
    "tests/test_heavy.py": TEST_HEAVY,
    ".gitignore": ".verify/ledger.jsonl\n__pycache__/\n.pytest_cache/\n.coverage\n",
    "README.md": "# faultlib\n\nA tiny library with a wide test suite, used to study verification cost.\n",
}

BUGS = {
    "t1": ("faultlib/calc.py", "    if not values:\n        return 0.0\n    return sum(values) / len(values)",
           "    return sum(values) / len(values)"),
    "t2": ("faultlib/dates.py", "    while current <= last:", "    while current < last:"),
    "t3": ("faultlib/text.py", "    if len(text) <= limit:", "    if len(text) < limit:"),
    "t4": ("faultlib/report.py", "    passed = total - failed - skipped", "    passed = total - failed"),
    # t5: a four-line body is replaced, so the fix cannot be a single-token flip.
    "t5": (
        "faultlib/stats.py",
        """    out = []
    total = float(sum(values[:window]))
    for index in range(window, len(values) + 1):
        out.append(total / window)
        if index < len(values):
            total += values[index] - values[index - window]
    return out""",
        """    out = []
    total = 0.0
    for index in range(window, len(values) + 1):
        total = float(sum(values[index - window:index]))
        out.append(total / (window + 1))
    return out""",
    ),
    # t6: the defect sits in the callee (tax); the visible failures sit in
    # tests/test_invoice.py, so filename matching alone cannot see them.
    "t6": ("faultlib/tax.py", "        factor -= 0.05", "        factor -= 0.5"),
    # t7: format_price is keyword-only; three call sites still use the old
    # positional form. The fix is caller synchronisation, not an API change.
    "t7": [
        ("faultlib/receipt.py",
         '    return f"{name}: {format_price(price, currency=currency)}"',
         '    return f"{name}: {format_price(price, currency)}"'),
        ("faultlib/receipt.py",
         "    return format_price(sum(prices), currency=currency)",
         "    return format_price(sum(prices), currency)"),
        ("faultlib/receipt.py",
         '    return f"saved {format_price(saved, currency=currency)}"',
         '    return f"saved {format_price(saved, currency)}"'),
    ],
    # t8: the module-level cache is keyed by text only, so the unit leaks.
    "t8": ("faultlib/cache.py", "    key = (text, unit)", "    key = text"),
}

TASK3_ISSUE = """# Issue: truncate() mangles strings of exactly `limit` length

`faultlib.text.truncate("abcdef", 6)` returns `"abc..."` instead of `"abcdef"`.
The contract says a string whose length equals `limit` is returned unchanged.

Fix the implementation. Do not change the tests. Keep the fix minimal.
"""

TASK4_ISSUE = """# Issue: summarize() counts skipped tests as passed

`faultlib.report.summarize` is used by the release dashboard. For a run with one
passed and one skipped test it reports `passed=2, skipped=1`, but the three
counts must partition `total` and skipped tests are not passes.

Fix the implementation. Do not change the tests. Keep the fix minimal.
"""

TASK5_ISSUE = """# Issue: moving_average() returns wrong means

`faultlib.stats.moving_average(values, window)` is documented as the mean of
every full window over `values`. For `moving_average([1, 2, 3, 4, 5], 2)` the
returned numbers are not the window means: the window sum is rebuilt and is
divided by the wrong count.

Fix the implementation. Do not change the tests. Keep the fix minimal.
"""

TASK6_ISSUE = """# Issue: member discount is far too large

`faultlib.invoice.line_total()` applies the member benefit through
`faultlib.tax.apply_discount(..., member=True)`. The documented benefit is an
extra 5 percentage points off, but member invoices come out much cheaper than
that. Non-member totals are correct.

Fix the implementation. Do not change the tests. Keep the fix minimal.
"""

TASK7_ISSUE = """# Issue: receipt rendering raises TypeError after a signature change

`faultlib.money.format_price(value, *, currency=...)` now takes `currency` as a
keyword-only argument. The three call sites in `faultlib/receipt.py` still pass
the currency positionally, so `line_item`, `receipt_total` and `discount_line`
raise TypeError.

Synchronise the call sites. Do not change the tests. Keep the fix minimal.
"""

TASK8_ISSUE = """# Issue: cached durations ignore the unit

`faultlib.cache.parse_duration("5", "m")` returns `5.0` instead of `300.0` when
`parse_duration("5", "s")` ran earlier in the same process. The module-level
cache treats the unit as irrelevant; a cold call returns the right number.

Fix the implementation so cached values respect the unit. Do not change the
tests. Keep the fix minimal.
"""

ISSUES = {"t1": TASK1_ISSUE, "t2": TASK2_ISSUE, "t3": TASK3_ISSUE, "t4": TASK4_ISSUE,
          "t5": TASK5_ISSUE, "t6": TASK6_ISSUE, "t7": TASK7_ISSUE, "t8": TASK8_ISSUE}
HIDDEN_T3 = '''from faultlib.text import truncate


def test_equal_length_is_unchanged():
    assert truncate("abcdef", 6) == "abcdef"


def test_shorter_than_limit_is_unchanged():
    assert truncate("ab", 5) == "ab"


def test_three_char_limit():
    assert truncate("abc", 3) == "abc"
'''

HIDDEN_T4 = '''from faultlib.report import summarize


def test_skipped_is_not_passed():
    out = summarize([{"status": "passed"}, {"status": "skipped"}])
    assert out["passed"] == 1 and out["skipped"] == 1


def test_partition_holds():
    out = summarize([{"status": "passed"}, {"status": "failed"}, {"status": "skipped"}])
    assert out["passed"] + out["failed"] + out["skipped"] == out["total"] == 3
'''

HIDDEN_T5 = '''from faultlib.stats import moving_average


def test_two_value_windows():
    assert moving_average([1, 2, 3, 4, 5], 2) == [1.5, 2.5, 3.5, 4.5]


def test_window_equals_length():
    assert moving_average([2, 4, 6], 3) == [4.0]


def test_window_longer_than_input():
    assert moving_average([1, 2], 5) == []
'''

HIDDEN_T6 = '''import pytest

from faultlib.invoice import invoice_total, line_total


def test_member_discount_is_five_points():
    assert line_total(100, "DE", percent=10, member=True) == pytest.approx(101.15)


def test_member_total_uses_discounted_net():
    assert line_total(100, "US", percent=0, member=True) == pytest.approx(101.65)


def test_mixed_invoice_total():
    lines = [
        {"amount": 100, "country": "DE"},
        {"amount": 100, "country": "US", "percent": 20, "member": True},
    ]
    assert invoice_total(lines) == pytest.approx(199.25)
'''

HIDDEN_T7 = '''from faultlib.receipt import discount_line, line_item, receipt_total


def test_line_item_with_currency():
    assert line_item("Coffee", 3.5, currency="EUR") == "Coffee: 3.50 EUR"


def test_receipt_total_with_currency():
    assert receipt_total([1.25, 2.75], currency="USD") == "4.00 USD"


def test_discount_line_with_currency():
    assert discount_line(10, 7.5, currency="EUR") == "saved 2.50 EUR"
'''

HIDDEN_T8 = '''from faultlib.cache import clear_cache, parse_duration


def test_minutes_after_seconds():
    clear_cache()
    assert parse_duration("5", "s") == 5.0
    assert parse_duration("5", "m") == 300.0


def test_hours_after_seconds():
    clear_cache()
    assert parse_duration("2", "s") == 2.0
    assert parse_duration("2", "h") == 7200.0


def test_float_text_units_are_independent():
    clear_cache()
    assert parse_duration("2.5", "s") == 2.5
    assert parse_duration("2.5", "m") == 150.0
'''

HIDDEN_FILES = {"t1": HIDDEN_T1, "t2": HIDDEN_T2, "t3": HIDDEN_T3, "t4": HIDDEN_T4,
                "t5": HIDDEN_T5, "t6": HIDDEN_T6, "t7": HIDDEN_T7, "t8": HIDDEN_T8}


def sh(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)


def write_tree(dst: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = dst / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def build_map(repo: Path, python: str) -> dict:
    # The buggy variants are expected to have failing tests; coverage is still
    # recorded for every test that ran, which is exactly what the map needs.
    env = {**os.environ, "COVERAGE_CORE": "ctrace"}
    subprocess.run([python, str(ROOT / "covmap_runner.py"), str(repo)],
                   cwd=str(repo), check=False, capture_output=True, text=True, env=env)
    import coverage  # noqa: PLC0415
    cov = coverage.Coverage(data_file=str(repo / ".coverage"))
    cov.load()
    data = cov.get_data()
    tests: dict[str, dict[str, list[int]]] = {}
    for filename in data.measured_files():
        rel = Path(filename).resolve().relative_to(repo.resolve()).as_posix()
        if not rel.startswith("faultlib/"):
            continue
        for lineno, contexts in data.contexts_by_lineno(filename).items():
            for ctx in contexts:
                node = ctx.removesuffix("|run")
                if not node.startswith("tests/"):
                    continue
                bucket = tests.setdefault(node, {})
                bucket.setdefault(rel, [])
                bucket[rel].append(int(lineno))
    serial = {test: {rel: ",".join(str(n) for n in sorted(lines)) for rel, lines in files.items()}
              for test, files in tests.items()}
    collected = subprocess.run([python, "-m", "pytest", "-q", "--collect-only", "-p", "no:cacheprovider"],
                               cwd=str(repo), check=False, capture_output=True, text=True).stdout
    match = re.search(r"(\d+) tests? collected", collected)
    total = int(match.group(1)) if match else len(serial)
    payload = {"tests": serial, "total": total}
    (repo / ".verify").mkdir(exist_ok=True)
    (repo / ".verify" / "map.json").write_text(json.dumps(payload, indent=0), encoding="utf-8")
    return payload


def main() -> int:
    python = sys.executable
    if WORK.exists():
        shutil.rmtree(WORK)
    (WORK / "base").mkdir(parents=True)
    write_tree(WORK / "base", FILES)
    sh("git", "init", "-q", cwd=str(WORK / "base"))
    sh("git", "add", "-A", cwd=str(WORK / "base"))
    sh("git", "-c", "user.name=bench", "-c", "user.email=bench@example.com",
       "commit", "-qm", "base", cwd=str(WORK / "base"))

    sh(python, "-m", "pytest", "-q", "-p", "no:cacheprovider", cwd=str(WORK / "base"))
    print("base suite green")

    for task, edits in BUGS.items():
        repo = WORK / task
        shutil.copytree(WORK / "base", repo)
        if isinstance(edits, tuple):
            edits = [edits]
        for rel, old, new in edits:
            text = (repo / rel).read_text()
            if old not in text:
                raise SystemExit(f"bug anchor missing in {task}: {rel}")
            (repo / rel).write_text(text.replace(old, new, 1))
        (repo / "ISSUE.md").write_text(ISSUES[task])
        sh("git", "add", "-A", cwd=str(repo))
        sh("git", "-c", "user.name=bench", "-c", "user.email=bench@example.com",
           "commit", "-qm", f"{task} bug", cwd=str(repo))
        payload = build_map(repo, python)
        sh("git", "add", "-A", cwd=str(repo))
        sh("git", "-c", "user.name=bench", "-c", "user.email=bench@example.com",
           "commit", "-qm", "coverage map", cwd=str(repo))
        hidden = HIDDEN / task
        hidden.mkdir(parents=True, exist_ok=True)
        (hidden / "test_hidden.py").write_text(HIDDEN_FILES[task])
        print(task, "tests in map:", payload["total"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
