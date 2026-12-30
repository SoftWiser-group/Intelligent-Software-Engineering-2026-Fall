"""Invoice totals composed from tax and money helpers."""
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
