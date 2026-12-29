"""Extract source-qualified edit groups from a validated unified diff."""
from dataclasses import dataclass
import re

from .search import relevance


_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:.*)$")
_FILE_META = ("old mode ", "new mode ", "new file mode ", "deleted file mode ",
              "similarity index ", "dissimilarity index ", "rename from ", "rename to ",
              "copy from ", "copy to ", "Binary files ")
_NO_NEWLINE = "\\ No newline at end of file"


@dataclass
class Edit:
    file: tuple
    hunk: str
    lines: list
    before: str = ""
    after: str = ""

    def render(self, context):
        parts = list(self.file)
        if self.hunk:
            parts.append(self.hunk)
        if context and self.before:
            parts.append(self.before)
        parts.extend(self.lines)
        if context and self.after:
            parts.append(self.after)
        return "\n".join(parts)


def _hunk(lines, start, file, result):
    match = _HUNK.fullmatch(lines[start])
    if not match or not file:
        return None
    old_total = int(match[2] or 1)
    new_total = int(match[4] or 1)
    index = start + 1
    old = new = 0
    pending = []
    before = ""
    while (old, new) != (old_total, new_total):
        if index == len(lines):
            return None
        line = lines[index]
        if line == _NO_NEWLINE and index > start + 1:
            if pending:
                pending.append(line)
        elif line.startswith(("+", "-")):
            pending.append(line)
            old += line.startswith("-")
            new += line.startswith("+")
        elif line.startswith(" "):
            if pending:
                result.append(Edit(file, lines[start], pending, before, line))
                pending = []
            old += 1
            new += 1
            before = line
        else:
            return None
        if old > old_total or new > new_total:
            return None
        index += 1
    if index < len(lines) and lines[index] == _NO_NEWLINE:
        if pending:
            pending.append(lines[index])
        index += 1
    if pending:
        result.append(Edit(file, lines[start], pending, before))
    return index


def _parse(raw):
    lines = raw.splitlines()
    i = 0
    preamble = []
    if lines and lines[0].startswith("commit "):
        while i < len(lines) and not lines[i].startswith(("diff --git ", "--- ")):
            preamble.append(lines[i])
            i += 1
    file = ()
    git_header = ""
    metadata = []
    result = []

    while i < len(lines):
        line = lines[i]
        if line.startswith("diff --git "):
            if metadata:
                result.append(Edit((git_header,), "", metadata))
            git_header = line
            file = (line,)
            metadata = []
        elif line.startswith(_FILE_META) and git_header:
            metadata.append(line)
        elif line.startswith("index ") and git_header:
            pass
        elif line.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ "):
            file = (line, lines[i + 1])
            if metadata:
                file = (git_header, *metadata, *file)
                metadata = []
            i += 1
        elif line.startswith("@@"):
            i = _hunk(lines, i, file, result)
            if i is None:
                return None
            continue
        elif line:
            return None
        i += 1
    if metadata:
        result.append(Edit((git_header,), "", metadata))
    return (preamble, result) if result else None


def compress(raw, question, budget, counter, *, command="", tool="", variant=""):
    parsed = _parse(raw)
    if not parsed:
        return None
    preamble, edits = parsed
    scores = relevance([e.render(False) for e in edits], question)
    # Cover each file's best change before filling in lower-ranking changes.
    ranked = sorted(range(len(edits)), key=lambda i: (-scores[i], i))
    seen = {}
    order = []
    for i in ranked:
        file = edits[i].file
        position = seen.get(file, 0)
        seen[file] = position + 1
        order.append((position, -scores[i], i))

    header = "\n".join([*preamble, f"[diff excerpt from {len(edits)} edit groups; source order]"]).lstrip("\n")
    remaining = budget - counter.text(header)
    selected = {}
    for _, _, i in sorted(order):
        if remaining < 1:
            break
        for context in (True, False):
            block = edits[i].render(context)
            cost = counter.text("\n\n" + block)
            if cost <= remaining:
                selected[i] = block
                remaining -= cost
                break
            if not (edits[i].before or edits[i].after):
                break
    if not selected:
        return None
    view = "\n\n".join([header, *(selected[i] for i in sorted(selected))])
    return view if counter.text(view) <= budget else None
