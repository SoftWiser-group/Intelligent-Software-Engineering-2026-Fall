"""Small module-level cache for parsed durations."""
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
