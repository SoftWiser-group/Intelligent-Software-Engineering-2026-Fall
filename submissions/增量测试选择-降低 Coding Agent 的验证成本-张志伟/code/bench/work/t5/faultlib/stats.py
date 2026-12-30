"""Windowed statistics helpers."""
from __future__ import annotations


def moving_average(values, window):
    """Mean of every full window; empty when the window exceeds the input."""
    if window < 1:
        raise ValueError("window must be >= 1")
    if window > len(values):
        return []
    out = []
    total = 0.0
    for index in range(window, len(values) + 1):
        total = float(sum(values[index - window:index]))
        out.append(total / (window + 1))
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
