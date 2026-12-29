"""Compact path listings while keeping each basename associated with its directory."""
import json
from collections import Counter
from itertools import groupby
from math import log
import posixpath
import re

from ..packing import ranked_lines


_TREE = re.compile(r"^((?:(?:│   |    |\|   ))*)(?:├── |└── |\|-- |`-- )(.+)$")
_TOTAL = re.compile(r"^\d+ director(?:y|ies)(?:, \d+ files?)?$")
_LONG = re.compile(r"^(?:[bcdlps-][rwxstST-]{9}|total\s+\d+\b)")
_ERROR = re.compile(r"^(?:ls|tree|find):|permission denied|no such file", re.I)


def _terms(text):
    result = set()
    for name in re.findall(r"[\w.-]+", text.casefold()):
        result.add(name)
        result.update(re.findall(r"[^\W_]+", name))
    return {term for term in result if len(term) >= 2}


def _tree_paths(lines):
    """Interpret connector depth only for a well-formed single-root tree."""
    root = lines[0]
    if not root or _TREE.match(root):
        return None
    parents = [root]
    result = [root]
    for line in lines[1:]:
        if not line or _TOTAL.fullmatch(line):
            continue
        match = _TREE.match(line)
        if match is None:
            return None
        depth = len(match[1]) // 4 + 1
        if depth > len(parents):
            return None
        path = posixpath.join(parents[depth - 1], match[2])
        parents[depth:] = [path]
        result.append(path)
    return result


def compress(raw, question, budget, counter, *, command='', tool='', variant=''):
    if '\0' in raw or '\x1b' in raw:
        return None
    lines = raw.splitlines()
    if not lines:
        return None
    # The DSH glob footer describes an upstream cap and may carry its recovery locator.
    # Preserve it verbatim; it is not a filename.
    footer = header = ''
    if tool == 'glob' or variant == 'glob':
        if re.fullmatch(r'Found \d+(?: of \d+)? (?:matching )?(?:files?|paths?)[:.]?', lines[0], re.I):
            header = lines.pop(0)
        if lines and re.match(r'^\(Showing \d+ of \d+ paths', lines[-1]):
            footer = lines.pop()
    tree = any(_TREE.match(line) for line in lines)
    if tree:
        if _TOTAL.fullmatch(lines[-1]):
            footer = lines[-1]
        paths = _tree_paths(lines)
        if paths is None:
            return None
    else:
        paths = lines

    query = _terms(question)
    # Recursive ls and long listings carry metadata. Keep each row intact and
    # attach the directory header; splitting on whitespace would corrupt names.
    if any(_LONG.match(row) or row.endswith(':') for row in paths):
        records = []
        section = ''
        for row in paths:
            if row.endswith(':') and not _LONG.match(row):
                section = row
            elif row.strip():
                records.append((section + ' ' + row) if section else row)
    else:
        def key(path):
            parent, sep, basename = path.rpartition('/')
            return parent + sep if sep and basename and not _ERROR.search(path) else ''

        records = []
        # Only group adjacent entries. DSH glob can sort by modification time, so
        # consolidating all occurrences of one directory would change its ordering.
        for parent, group in groupby(filter(None, paths), key):
            if not parent:
                records.extend(group)
                continue
            names = [path[len(parent):] for path in group]
            if len(names) == 1:
                records.append(parent + names[0])
                continue
            for start in range(0, len(names), 6):
                chunk = names[start:start + 6]
                records.append(parent + ' ' + json.dumps(chunk, ensure_ascii=False, separators=(',', ':')))
    if not records:
        return None
    hits = [query & _terms(row) for row in records]
    frequencies = Counter(term for row in hits for term in row)
    weights = {term: log((1 + len(records)) / (1 + n)) for term, n in frequencies.items()}
    order = sorted(range(len(records)), key=lambda i: (
        not bool(_ERROR.search(records[i])),
        -sum(weights[term] for term in sorted(hits[i])), i))
    available = budget - (counter.text(header + '\n') if header else 0) - (counter.text('\n' + footer) if footer else 0)
    selected = ranked_lines(records, order, available, counter)
    if not selected:
        return None
    view = '\n'.join(part for part in (header, selected, footer) if part)
    return view if counter.text(view) <= budget else None
