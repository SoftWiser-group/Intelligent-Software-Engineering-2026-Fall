"""Keep diagnostic events, their source-local context and query-related records."""
import re

from .search import packed_records, parse_dsh, relevance


_ERROR = re.compile(r"\b(?:error|err|fatal|panic|failed|failure|critical|exception|traceback)\b|\b\w+(?:Error|Exception)\b", re.I)
_WARN = re.compile(r"\bwarn(?:ing)?\b", re.I)
_STACK = re.compile(r'^\s*(?:at\s+\S+|File "[^"]+", line \d+|Caused by:|During handling of |goroutine \d+)', re.I)
_SUMMARY = re.compile(r"\b(?:summary|completed|aborted|rolled back|recovered|exit(?:ed)? (?:status|code))\b|\b\d+\s+(?:passed|failed)\b", re.I)
_TRACE_ID = re.compile(
    r"""(?<![\w.-])["']?trace(?:[._-]?id)?["']?\s*[:=]\s*(?P<q>["']?)"""
    r"""(?P<id>[\w][\w.:/-]*)(?P=q)(?=$|[\s,;|)}\]])""", re.I)
_GLOBAL_ID = re.compile(r"(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})", re.I)
_OUTCOME = r"(?:completed|finished|succeeded|failed|aborted|cancelled|canceled|terminated|timed out|rolled back|done)"
_END = re.compile(r"\b" + _OUTCOME + r"\b", re.I)
_INTERMEDIATE = re.compile(
    r"\b(?:retrying|will retry|retry scheduled|scheduled for retry)\b|"
    r"\b(?:not(?: yet)?|(?:stage|phase|step|attempt|span)(?:[ :=#-]+[\w.-]+)?)\s+" + _OUTCOME + r"\b", re.I)
_START = re.compile(r"\b(?:started|accepted|assigned|dispatched)\b", re.I)


def _trace_id(line):
    ids = {m["id"] for m in _TRACE_ID.finditer(line)}
    if len(ids) == 1:
        value = ids.pop()
        if value.casefold() not in {"null", "none", "unknown", "n/a"} and value.strip("0-"):
            return value
    return None


def _trace_pairs(lines, hits, seeds):
    """Resolve the top query anchors to terminal events before unrelated lines spend the budget."""
    bindings = {}
    for i in seeds:
        value = _trace_id(lines[i])
        if value is not None and not _END.search(lines[i]):
            bindings[i] = value
    if not bindings:
        return []

    events = {value: [] for value in bindings.values()}
    for i, line in enumerate(lines):
        value = _trace_id(line)
        if value in events:
            closed = bool(_END.search(line)) and not _INTERMEDIATE.search(line)
            if closed or _START.search(line):
                events[value].append((i, closed))

    pairs = []
    for anchor, value in bindings.items():
        # Starts from later stages can share the task's trace. Once the task
        # has ended, a fresh start bounds this occurrence of a reused ID.
        last_end = None
        for i, closed in events[value]:
            if hits:
                if hits[i].path != hits[anchor].path or hits[i].number <= hits[anchor].number:
                    continue
            elif i <= anchor:
                continue
            if closed:
                last_end = i
            elif last_end is not None:
                break
        if last_end is not None:
            pairs.append((anchor, last_end))
        elif hits and _GLOBAL_ID.fullmatch(value):
            # Grep groups files, not times. Only an unambiguous distributed
            # identifier can attribute a terminal event in another file.
            ends = [i for i, closed in events[value] if closed]
            if len(ends) == 1 and hits[ends[0]].path != hits[anchor].path:
                pairs.append((anchor, ends[0]))
    return pairs


def compress(raw, question, budget, counter, *, command="", tool="", variant=""):
    tail = ""
    hits = None
    if raw.startswith("Found "):
        parsed = parse_dsh(raw)
        if parsed is None:
            return None
        hits, tail = parsed
        lines = [hit.text for hit in hits]
        display = [hit.display() for hit in hits]
    else:
        lines = raw.splitlines()
        display = lines
    if not lines:
        return None
    scores = relevance(lines, question)
    errors = [i for i, line in enumerate(lines) if _ERROR.search(line)]
    warnings = [i for i, line in enumerate(lines) if _WARN.search(line)]
    summaries = [i for i, line in enumerate(lines) if _SUMMARY.search(line)]
    traces = [i for i, line in enumerate(lines) if _STACK.search(line)]
    related = sorted((i for i, score in enumerate(scores) if score > 0), key=lambda i: (-scores[i], i))

    # Identical warning messages can occur in distinct files and represent
    # distinct events. Group duplicates only within the same source.
    unique_warnings = {}
    for i in warnings:
        unique_warnings.setdefault((hits[i].path if hits else None, lines[i]), i)
    anchors = []
    if errors:
        anchors.extend([max(errors, key=scores.__getitem__), errors[-1], errors[0]])
    anchors.extend(related[:3])
    anchors.extend(summaries[-2:])
    anchors.extend(sorted(errors, key=lambda i: -scores[i]))
    anchors.extend(traces)
    anchors.extend(related)
    anchors.extend(unique_warnings.values())
    anchors.extend([len(lines) - 1, 0])
    anchors = list(dict.fromkeys(anchors))

    neighbors = []
    for i in anchors:
        for j in (i - 1, i + 1):
            if not 0 <= j < len(lines):
                continue
            if hits and (hits[j].path != hits[i].path or abs(hits[j].number - hits[i].number) != 1):
                continue
            neighbors.append(j)

    # Prefer at least one surrounding cause/frame before filling the packet
    # with weak keyword hits and repeated INFO records.
    important = set(errors) | set(traces) | set(summaries) | set(related[:3])
    top = [i for i in anchors if i in important]
    pairs = _trace_pairs(lines, hits, related[:3])
    linked = [i for pair in pairs for i in pair]
    priorities = list(dict.fromkeys(linked + top + neighbors[:12] + anchors + neighbors))
    view = packed_records(display, priorities, tail, budget, counter)
    if pairs and view:
        kept = set(view.splitlines())
        if any(display[i] not in kept for i in pairs[0]):
            return None
    return view
