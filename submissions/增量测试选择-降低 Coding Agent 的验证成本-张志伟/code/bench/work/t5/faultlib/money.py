"""Money formatting helpers."""
from __future__ import annotations


def format_price(value, *, currency="USD"):
    if value < 0:
        raise ValueError("value must be >= 0")
    return f"{value:.2f} {currency}"


def round_money(value):
    return round(value + 1e-9, 2)
