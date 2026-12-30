"""Report helpers."""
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
