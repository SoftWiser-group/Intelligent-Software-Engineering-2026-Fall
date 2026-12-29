"""Select relevant grep records across files, preserving every selected location."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from math import log1p
import re

from ..packing import ranked_lines


_WORD = re.compile(r"[^\W_]+", re.UNICODE)
_FOUND = re.compile(r"Found \d+(?: of \d+)? match(?:es)?")
_DSH_ROW = re.compile(r"Line (\d+): (.*)")
_MATCH = re.compile(r"^(.+?):(\d+):(.*)$")
_CONTEXT = re.compile(r"^(.+?)-(\d+)-(.*)$")


@dataclass(frozen=True)
class Hit:
    path: str
    number: int
    text: str
    match: bool = True

    def display(self):
        separator = ":" if self.match else "-"
        return f"{self.path}{separator}{self.number}{separator}{self.text}"


def parse_dsh(raw):
    """Return (records, original spill notice), or None on an unrecognized envelope."""
    lines = raw.splitlines()
    if not lines or not _FOUND.fullmatch(lines[0]):
        return None
    tail = ""
    if " of " in lines[0]:
        if not (lines[-1].startswith(("(Full grep result stored at:", "(The complete result could not be saved;"))
                and lines[-1].endswith(")")):
            return None
        tail = lines[0] + "\n" + lines.pop()
    path = None
    hits = []
    for line in lines[1:]:
        if not line:
            path = None
        elif path is None:
            path = line
        else:
            row = _DSH_ROW.fullmatch(line)
            if not row:
                return None
            hits.append(Hit(path, int(row[1]), row[2]))
    return (hits, tail) if hits else None


def _read_events(raw):
    hits = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
            typ = event["type"]
            data = event["data"]
            if typ in ("begin", "end", "summary") and isinstance(data, dict):
                continue
            if typ not in ("match", "context"):
                return None
            path, source, number = data["path"]["text"], data["lines"]["text"], data["line_number"]
            if (not isinstance(path, str) or not path or "\n" in path or "\r" in path
                    or not isinstance(source, str) or type(number) is not int or number < 1):
                return None
            for offset, part in enumerate(source.rstrip("\r\n").split("\n")):
                hits.append(Hit(path, number + offset, part.removesuffix("\r"), typ == "match"))
        except (KeyError, TypeError, ValueError, RecursionError):
            return None
    return (hits, "") if hits else None


def _read_text(raw):
    hits = []
    for line in raw.splitlines():
        if line == "--" or not line.strip():
            continue
        match = _MATCH.match(line)
        row = match or _CONTEXT.match(line)
        if not row:
            return None
        hits.append(Hit(row[1], int(row[2]), row[3], match is not None))
    return (hits, "") if hits else None


def relevance(texts, question):
    """BM25 over question terms, with document lengths counted before query filtering."""
    terms = set(_WORD.findall(question.casefold()))
    if not terms:
        return [0.0] * len(texts)
    lengths, frequencies = [], []
    df = Counter()
    for text in texts:
        words = _WORD.findall(text.casefold())
        counts = Counter(word for word in words if word in terms)
        lengths.append(len(words))
        frequencies.append(counts)
        df.update(counts.keys())
    avg = max(1, sum(lengths) / max(1, len(texts)))
    idf = {word: log1p((len(texts) - count + 0.5) / (count + 0.5)) for word, count in df.items()}
    return [sum(idf[word] * freq * 2.2 / (freq + 1.2 * (0.25 + 0.75 * length / avg))
                for word, freq in counts.items()) for length, counts in zip(lengths, frequencies)]


def packed_records(lines, priorities, tail, budget, counter):
    """Keep upstream truncation and recovery instructions with the retained records."""
    reserve = counter.text("\n" + tail) if tail else 0
    if reserve >= budget:
        return None
    body = ranked_lines(lines, priorities, budget - reserve, counter)
    if not body:
        return None
    view = body + "\n" + tail if tail else body
    return view if counter.text(view) <= budget else None


def compress(raw, question, budget, counter, *, command="", tool="", variant=""):
    if raw.lstrip().startswith("{"):
        parsed = _read_events(raw)
    elif raw.startswith("Found "):
        parsed = parse_dsh(raw)
    else:
        parsed = _read_text(raw)
    if not parsed:
        return None
    hits, tail = parsed
    scores = relevance([f"{h.path} {h.text}" for h in hits], question)
    matches = [i for i, h in enumerate(hits) if h.match]
    if not matches:
        return None

    # Round-robin by within-file rank. The best match sets each file's place.
    matches.sort(key=lambda i: (-scores[i], i))
    per_file = defaultdict(int)
    ranked = []
    for i in matches:
        path = hits[i].path
        ranked.append((per_file[path], -scores[i], i))
        per_file[path] += 1
    order = [i for _, _, i in sorted(ranked)]
    # Explicit grep -C context is useful beside its own match, especially when
    # many unrelated matches compete for the remaining budget.
    priorities = []
    for i in order:
        priorities.append(i)
        for j in (i - 1, i + 1):
            if (0 <= j < len(hits) and hits[j].path == hits[i].path and not hits[j].match
                    and abs(hits[j].number - hits[i].number) == 1):
                priorities.append(j)
    return packed_records([h.display() for h in hits], priorities, tail, budget, counter)
