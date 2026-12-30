"""Tax and discount rules."""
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
