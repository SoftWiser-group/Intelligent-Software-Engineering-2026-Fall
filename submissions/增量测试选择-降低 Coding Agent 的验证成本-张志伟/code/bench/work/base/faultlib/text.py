"""Text helpers."""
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
