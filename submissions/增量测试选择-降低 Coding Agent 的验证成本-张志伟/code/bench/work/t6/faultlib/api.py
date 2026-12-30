"""Tiny pagination and URL helpers."""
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
