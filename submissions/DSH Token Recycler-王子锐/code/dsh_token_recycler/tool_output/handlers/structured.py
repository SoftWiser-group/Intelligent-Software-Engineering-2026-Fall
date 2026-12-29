"""Compact JSON losslessly first, then select whole source-addressed records."""
from collections import Counter
import re

from ...json_codec import encode_json, make_pointer, parse_json


WORDS = re.compile(r"[^\W_]+", re.UNICODE)
FAILURE = re.compile(r"\b(?:error|failed|failure|fatal|panic|critical|denied|exception|timeout)\b", re.I)
STATUS_FIELDS = {"state", "status", "level", "severity", "type", "kind", "outcome"}
ERROR_FIELDS = {"error", "exception", "failure", "errors", "exceptions", "traceback"}


def _json_records(value, path=()):
    if isinstance(value, list):
        for index, item in enumerate(value):
            yield make_pointer((*path, index)), item
    elif isinstance(value, dict) and value:
        for key, child in value.items():
            yield from _json_records(child, (*path, key))
    else:
        yield make_pointer(path), value


def _signals(value, field=""):
    """Read categorical rarity and failure signals without mistaking error:null for an error."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield from _signals(child, key.casefold())
    elif isinstance(value, list):
        for item in value:
            yield from _signals(item, field)
    else:
        text = str(value).casefold()
        category = (field, text) if field in STATUS_FIELDS and len(text) <= 80 else None
        severity = 0
        if field in ERROR_FIELDS and text not in {"none", "null", "", "false", "0", "ok"}:
            severity = 2
        elif field in {"status_code", "http_status", "http_code"} and re.fullmatch(r"[45]\d\d", text):
            severity = 2
        elif FAILURE.search(text):
            severity = 2
        elif text in {"warn", "warning", "degraded"}:
            severity = 1
        yield category, severity


def _records_view(records, question, budget, counter, location_key):
    words = set(WORDS.findall(question.casefold()))
    records = list(records)
    counts = Counter()
    scores = []
    entries = []
    for location, value in records:
        entry = encode_json({location_key: location, "value": value})
        entries.append(entry)
        signals = list(_signals(value))
        categories = {category for category, _ in signals if category}
        counts.update(categories)
        hits = len(words.intersection(WORDS.findall(entry.casefold())))
        severity = max((s for _, s in signals), default=0)
        scores.append((hits, severity, categories))
    if not entries:
        return None

    def priority(index):
        hits, severity, categories = scores[index]
        rarity = max((1 / counts[key] for key in categories), default=0)
        return hits, severity, rarity, index in (0, len(entries) - 1)

    prefix = '{"total":' + str(len(entries)) + ',"records":['
    chosen = []
    remaining = budget - counter.text(prefix + "]}")
    for index in sorted(range(len(entries)), key=priority, reverse=True):
        # Each retained value is intact. A one-token emergency truncation could
        # turn a number, ID or error message into a different answer.
        size = counter.text(entries[index]) + int(bool(chosen))
        if size <= remaining:
            chosen.append(index)
            remaining -= size
        elif not chosen:
            # Token merges at the envelope boundary can make a close fit.
            candidate = prefix + entries[index] + "]}"
            if counter.text(candidate) <= budget:
                return candidate
        if remaining < 5:
            break
    while chosen:
        candidate = prefix + ",".join(entries[i] for i in sorted(chosen)) + "]}"
        if counter.text(candidate) <= budget:
            return candidate
        chosen.pop()
    return None


def _jsonl(raw):
    rows = []
    for line_no, line in enumerate(raw.split("\n"), 1):
        if line.strip():
            rows.append((line_no, parse_json(line)))
    return rows


def compress(raw, question, budget, counter, *, command="", tool="", variant=""):
    """Select JSON records by question terms, failure signals and category rarity."""
    try:
        if variant != "jsonl":
            try:
                value = parse_json(raw)
            except ValueError:
                if variant == "json" or "\n" not in raw.strip():
                    return None
            else:
                compact = encode_json(value)
                if counter.text(compact) <= budget:
                    return compact
                return _records_view(_json_records(value), question, budget, counter, "path")
        rows = _jsonl(raw)
        if not rows:
            return None
        # Preserve physical line numbers in a lossless JSONL view, including
        # empty lines. A sparse selection exposes explicit one-based line IDs.
        compact = ["" for _ in raw.split("\n")]
        for line_no, record in rows:
            compact[line_no - 1] = encode_json(record)
        rendered = "\n".join(compact)
        if counter.text(rendered) <= budget:
            return rendered
        return _records_view(rows, question, budget, counter, "line")
    except (ValueError, RecursionError):
        return None
