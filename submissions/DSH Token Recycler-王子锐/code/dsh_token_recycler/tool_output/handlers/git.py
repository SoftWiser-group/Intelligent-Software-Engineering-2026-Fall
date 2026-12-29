"""Render Git working-tree states or commit subjects from the supplied stdout."""
import re
import shlex

from ..packing import ranked_lines


_SECTIONS = {
    'Changes to be committed:': 'staged',
    'Changes not staged for commit:': 'unstaged',
    'Untracked files:': 'untracked',
    'Unmerged paths:': 'unmerged',
}
_COMMIT = re.compile(r"^commit ([a-f\d]{7,64})\b", re.I)
_ONELINE = re.compile(r"^[*|\\/ ]*[a-f\d]{5,64}\s+\S", re.I)
_BRANCH = re.compile(r"^(On branch |HEAD detached |## |# branch\.)")
_SHORT = re.compile(r"^(?:[ MADRCUT?!][ MADRCUT?!] |[12u?!] )")
_CONFLICT = re.compile(r"^(?:unmerged |(?:DD|AU|UD|UA|DU|AA|UU) |u )")


def _subjects(lines):
    if any(_COMMIT.match(line) for line in lines):
        records = []
        header = None
        for line in lines:
            if _COMMIT.match(line):
                if header:
                    records.append(header)
                header = line
            elif header and line.startswith('    ') and line.strip():
                records.append(header + '  ' + line.strip())
                header = None
        if header:
            records.append(header)
        return records
    nonempty = [line for line in lines if line.strip()]
    return nonempty if nonempty and all(_ONELINE.match(line) for line in nonempty) else []


def compress(raw, question, budget, counter, *, command='', tool='', variant=''):
    if '\0' in raw or '\x1b' in raw:
        return None
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    # A caller requesting patches, path lists, stats or custom metadata needs more
    # than the commit/subject pairs this compact view can faithfully represent.
    data_flags = {"--name-only", "--name-status", "--numstat", "--stat", "--shortstat",
                  "--dirstat", "--compact-summary", "--summary", "--patch", "--raw",
                  "--format", "--date", "--notes", "--show-signature", "-p", "-L"}
    if (variant == "log" or "log" in words) and any(
            word.split("=", 1)[0] in data_flags or word.startswith(("-L", "--pretty="))
            for word in words):
        return None
    lines = raw.splitlines()
    if any(line.startswith(('diff --git ', '@@ ')) for line in lines):
        return None
    if not lines:
        return None
    if any(_COMMIT.match(line) for line in lines) or 'log' in command.split() or _ONELINE.match(lines[0]):
        records = _subjects(lines)
    else:
        records = []
        section = ''
        for line in lines:
            stripped = line.strip()
            if line in _SECTIONS:
                section = _SECTIONS[line]
            elif line.startswith(('fatal:', 'error:', 'warning:')) or _BRANCH.match(line):
                records.append(line)
            elif stripped.startswith('(use '):
                continue
            elif section and line.startswith((' ', '\t')) and stripped:
                records.append(section + ' ' + stripped)
            elif _SHORT.match(line) or line.startswith(('nothing to commit', 'Your branch ', 'no changes added')):
                records.append(line)
            elif stripped:
                # New Git sections (rebase/bisect etc.) may change the meaning of the next entries.
                return None
    if not records:
        return None
    terms = set(re.findall(r"[\w.-]{2,}", question.lower()))
    def priority(i):
        row = records[i]
        return (not bool(_CONFLICT.match(row) or row.startswith(('error:', 'fatal:'))),
                -len(terms.intersection(re.findall(r"[\w.-]+", row.lower()))),
                not bool(_BRANCH.match(row)), bool(re.match(r"^(?:untracked |\?\? |\? )", row)), i)
    return ranked_lines(records, sorted(range(len(records)), key=priority), budget, counter)
