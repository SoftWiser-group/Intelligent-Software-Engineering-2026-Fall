"""Receipt rendering (a call site of the money API)."""
from __future__ import annotations

from .money import format_price


def line_item(name, price, currency="USD"):
    return f"{name}: {format_price(price, currency=currency)}"


def receipt_total(prices, currency="USD"):
    return format_price(sum(prices), currency=currency)


def discount_line(original, paid, currency="USD"):
    saved = original - paid
    return f"saved {format_price(saved, currency=currency)}"
