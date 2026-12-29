"""Collect diagnostic records without running a compiler or rebuilding a project."""
import re

from ..packing import ranked_lines


# GCC/Clang, TypeScript's two usual location formats, and ESLint's unix format.
_LOC = re.compile(r"^(.+?(?::\d+(?::\d+)?|\(\d+,\d+\))\s*:?\s*(?:-\s*)?"
                  r"(?:fatal error|error|warning|note)\b.*)$", re.I)
_RUST = re.compile(r"^(?:error(?:\[E\d+\])?|warning)(?::|\s*:)", re.I)
_ESLINT = re.compile(r"^\s*\d+:\d+\s+(?:error|warning)\s+\S", re.I)
_FILENAME = re.compile(r"^(?:[A-Za-z]:)?[^\r\n]*\.(?:[cm]?[jt]sx?|vue|svelte)$", re.I)
_END = re.compile(r"^\s*(?:[✖×]?\s*\d+ problems?\b|\d+ (?:errors?|warnings?) generated\b|"
                  r"Found \d+ errors?\b|Finished (?:`[^\n]+`|dev|release)|"
                  r"(?:npm ERR!|npm error) (?:code|command|errno|exit)|error: (?:could not compile|aborting due to))", re.I)
_RUST_SRC = re.compile(r"^\s*(?:-->|:::|\d+\s*\||\||= (?:help|note):)")
_FATAL = re.compile(r"^\s*(?:fatal(?: error)?:|(?:ld|collect2|make(?:\[\d+\])?):.*(?:error|undefined reference|\*\*\*)|"
                    r"ERROR in\b|Module not found:|Module build failed|npm (?:ERR!|error)\b)", re.I)
_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def compress(raw, question, budget, counter, *, command='', tool='', variant=''):
    sentences = [_ANSI.sub('', text).rstrip() for text in raw.splitlines()]
    file = ''
    records = []
    i = 0
    while i < len(sentences):
        line = sentences[i]
        i += 1
        if _FILENAME.match(line.strip()):
            file = line.strip()
            continue
        if _ESLINT.match(line):
            if not file:
                return None
            records.append(file + '\n' + line)
        elif _END.match(line) or _FATAL.match(line):
            records.append(line)
        elif _LOC.match(line) or _RUST.match(line):
            details = []
            while i < len(sentences):
                follow = sentences[i]
                if not follow:
                    break
                if _RUST_SRC.match(follow) or (
                        follow.startswith((' ', '\t')) and not _ESLINT.match(follow) and
                        i + 1 < len(sentences) and re.match(r'^\s*[~^]+', sentences[i + 1])):
                    details.append(follow)
                elif re.match(r'^\s*[~^]+', follow):
                    details.append(follow)
                else:
                    break
                i += 1
            # Always retain the first source location. An enormous annotated excerpt may be omitted.
            excerpt = details[:6]
            if len(details) > len(excerpt):
                excerpt.append(f'[… {len(details) - len(excerpt)} diagnostic lines omitted …]')
            records.append('\n'.join([line, *excerpt]))
    if not records:
        return None
    words = set(re.findall(r"[\w.-]{2,}", question.casefold()))
    def priority(i):
        row = records[i]
        summary = bool(_END.match(row))
        fatal = bool(re.search(r"\b(?:fatal|error|failed|undefined reference)\b", row, re.I))
        return (not fatal, -len(words.intersection(re.findall(r"[\w.-]+", row.casefold()))), summary, i)
    return ranked_lines(records, sorted(range(len(records)), key=priority), budget, counter)
