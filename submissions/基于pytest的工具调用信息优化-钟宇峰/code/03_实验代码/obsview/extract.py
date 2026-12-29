"""Command-aware extraction of the decision-relevant parts of a bash observation.

Every extractor receives the raw combined stdout/stderr and returns a list of
:class:`Section` objects ordered by decreasing priority. The renderer then spends a
token budget on them, so a section is *deferred* (kept in the spilled full log) rather
than lost.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Section:
    priority: int
    title: str
    text: str


@dataclass
class Extraction:
    kind: str = "generic"
    summary: str = ""
    sections: list[Section] = field(default_factory=list)
    cleaned: str = ""


# --------------------------------------------------------------------------- #
# repeated-line collapse
# --------------------------------------------------------------------------- #

_SIG_WORDS = 5


def _signature(line: str) -> str:
    """Prefix signature of a line: its first few word-ish tokens, digits removed.

    `warning: CRLF will be replaced by LF in a/b.md.` and
    `warning: CRLF will be replaced by LF in c/d.py.` share a signature, so a run of them
    can be collapsed into one line plus a counter.
    """
    words = re.findall(r"[A-Za-z_.>]+", line)[:_SIG_WORDS]
    return " ".join(words).lower() if len(words) >= 3 else ""


def collapse_repeats(text: str, keep_cycles: int = 1, min_cycles: int = 4, max_period: int = 3) -> str:
    """Collapse runs where a short block of lines repeats many times.

    `git diff` on a CRLF working tree emits two lines per file (`warning: CRLF ...` plus the
    follow-up sentence), so the repeat period is 2, not 1; a period of 1 also covers plain
    identical lines. A run is collapsed once the same block repeats `min_cycles` times.
    """
    lines = text.splitlines()
    sigs = [_signature(line) for line in lines]
    out: list[str] = []
    i, n = 0, len(lines)
    while i < n:
        done = False
        for period in range(1, max_period + 1):
            need = period * min_cycles
            if not sigs[i] or i + need > n or not all(sigs[i : i + period]):
                continue
            j = i + period
            while j + period <= n and sigs[j : j + period] == sigs[i : i + period]:
                j += period
            if j - i < need:
                continue
            out.extend(lines[i : i + period * keep_cycles])
            out.append(f"[+{j - i - period * keep_cycles} similar lines: {lines[i][:90]}]")
            i = j
            done = True
            break
        if not done:
            out.append(lines[i])
            i += 1
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


# --------------------------------------------------------------------------- #
# command classification
# --------------------------------------------------------------------------- #

TEST_RE = re.compile(r"(?:^|[\s;&|])(?:python[\d.]*\s+-m\s+)?(?:pytest|py\.test)(?:\s|$)")
UNITTEST_RE = re.compile(r"python[\d.]*\s+-m\s+(?:unittest|pytest)")
PYFILE_RE = re.compile(r"(?:^|[\s;&|])python[\d.]*?\s+[^\s-]")
GREP_RE = re.compile(r"(?:^|[\s;&|])(?:grep|egrep|fgrep|rg|ag)\s")
LS_RE = re.compile(r"(?:^|[\s;&|])(?:ls|find|tree|du|df)\b")
READ_RE = re.compile(r"(?:^|[\s;&|])(?:cat|head|tail|nl|sed|awk|less|more|wc)\b")
GITDIFF_RE = re.compile(r"(?:^|[\s;&|])git\s+(?:diff|show)\b")
GIT_RE = re.compile(r"(?:^|[\s;&|])git\s+(status|log|add|commit|checkout|stash|branch|blame|grep)\b")
BUILD_RE = re.compile(r"(?:^|[\s;&|])(?:pip[\d.]*|python[\d.]*\s+-m\s+pip|npm|yarn|uv|conda|make|cmake|gcc|cc)\s")

# a compound command (`cat f; git log`) is dominated by its most informative segment
_KIND_RANK = {"pytest": 9, "pyrun": 8, "build": 7, "gitdiff": 6, "grep": 5, "read": 4, "list": 3, "git": 2}


def classify(command: str) -> str:
    kinds: set[str] = set()
    for seg in re.split(r"\|\||&&|;|\|", command):
        seg = seg.strip()
        if not seg:
            continue
        if TEST_RE.search(seg) or UNITTEST_RE.search(seg):
            kinds.add("pytest")
        elif GITDIFF_RE.search(seg):
            kinds.add("gitdiff")
        elif GIT_RE.search(seg):
            kinds.add("git")
        elif GREP_RE.search(seg):
            kinds.add("grep")
        elif BUILD_RE.search(seg):
            kinds.add("build")
        elif LS_RE.search(seg):
            kinds.add("list")
        elif PYFILE_RE.search(seg) and not READ_RE.search(seg):
            kinds.add("pyrun")
        elif READ_RE.search(seg):
            kinds.add("read")
    if not kinds:
        return "generic"
    return max(kinds, key=lambda k: _KIND_RANK[k])


# --------------------------------------------------------------------------- #
# pytest
# --------------------------------------------------------------------------- #

_COUNT_RE = re.compile(r"^=*\s*(\d+ (?:failed|error|errors|passed|skipped|xfailed|xpassed|warning).*?)\s*=*$", re.M)
_FAILED_RE = re.compile(r"^(FAILED|ERROR)\s+(\S+)(?:\s+-\s+(.*))?$", re.M)
_SUMMARY_SPLIT = re.compile(r"^=+ (FAILURES|ERRORS) =+$", re.M)
_ASSERT_LINE = re.compile(r"^(?:E\s+|\s*>|assert |\s*def test)")


def extract_pytest(out: str) -> Extraction:
    counts = [m.group(1).strip() for m in _COUNT_RE.finditer(out) if "passed" in m.group(1) or "failed" in m.group(1)]
    counts = re.sub(r"\s+in [\d.]+s$", "", counts[-1]) if counts else ""
    failed = [f"{m.group(1)} {m.group(2)}" + (f" - {m.group(3)}" if m.group(3) else "") for m in _FAILED_RE.finditer(out)]
    if not counts and failed:
        # the agent often pipes pytest through `tail`/`grep`, losing the counts line
        nfail = sum(1 for f in failed if f.startswith("FAILED"))
        nerr = sum(1 for f in failed if f.startswith("ERROR"))
        counts = ", ".join(p for p in (f"{nfail} failed" if nfail else "", f"{nerr} error(s)" if nerr else "") if p) + " (counted)"

    sections: list[Section] = []
    if failed:
        sections.append(Section(1, "failed tests", "\n".join(failed[:15]) + ("\n..." if len(failed) > 15 else "")))

    # assertion blocks: split on the FAILURES / ERRORS banners
    blocks: list[str] = []
    parts = _SUMMARY_SPLIT.split(out)
    # parts = [pre, banner1, body1, banner2, body2, ...]
    for i in range(1, len(parts) - 1, 2):
        body = parts[i + 1]
        body = re.split(r"^=+ short test summary|^=+ warnings summary", body, maxsplit=1, flags=re.M)[0]
        blocks.extend(_clean_failure_blocks(body))
    if blocks:
        sections.append(Section(2, "failure detail", "\n".join(blocks[:4])))

    # collection errors / import errors often only appear inline
    errs = [ln for ln in out.splitlines() if re.match(r"^(E\s+)?(ImportError|ModuleNotFoundError|SyntaxError|TypeError|AttributeError|NameError)", ln)]
    if errs and not blocks:
        sections.append(Section(2, "errors", "\n".join(errs[:10])))
    return Extraction("pytest", counts or "no test summary", sections)


def _clean_failure_blocks(body: str) -> list[str]:
    """Keep the informative core of each failure: test id, assert lines, last user frame."""
    blocks = re.split(r"^_{5,} (.+?) _{5,}$", body, flags=re.M)
    result: list[str] = []
    for i in range(1, len(blocks) - 1, 2):
        name, chunk = blocks[i].strip(), blocks[i + 1]
        lines = chunk.splitlines()
        keep: list[str] = []
        for ln in lines:
            if re.match(r"^(E\s+|\s*>|-{5,}\s*captured|<{5,}|>{5,})", ln):
                keep.append(ln.rstrip())
            elif re.match(r"^\S+\.py:\d+: ", ln):
                keep.append(ln.rstrip())
        if len(keep) > 14:
            keep = keep[:10] + ["..."] + keep[-3:]
        result.append(f"### {name}\n" + "\n".join(keep))
    return result


# --------------------------------------------------------------------------- #
# generic tracebacks (python script runs, pytest import failures)
# --------------------------------------------------------------------------- #

TB_FRAME = re.compile(r'^\s*File "([^"]+)", line (\d+), in (.+)$')
EXC_LINE = re.compile(r"^([A-Za-z_][\w.]*(?:Error|Exception|Warning|Interrupt|Exit)):?\s*(.*)$")


def extract_traceback(out: str) -> Extraction | None:
    if "Traceback (most recent call last)" not in out:
        return None
    lines = out.splitlines()
    idx = max(i for i, ln in enumerate(lines) if "Traceback (most recent call last)" in ln)
    tail = lines[idx:]
    frames = []
    cur = None
    for ln in tail:
        m = TB_FRAME.match(ln)
        if m:
            cur = (m.group(1), m.group(2), m.group(3))
            frames.append(cur)
    exc = ""
    for ln in reversed(tail):
        m = EXC_LINE.match(ln.strip())
        if m:
            exc = ln.strip()
            break
    keep = frames[-3:]
    body = "\n".join(f'  File "{f}", line {ln}, in {fn}' for f, ln, fn in keep)
    if exc:
        body += "\n" + exc
    return Extraction("traceback", exc or "traceback", [Section(0, "exception", body)])


# --------------------------------------------------------------------------- #
# grep / rg
# --------------------------------------------------------------------------- #

GREP_HIT = re.compile(r"^([^:\n]{1,300}):(\d+):(.*)$")
GREP_CTX = re.compile(r"^([^:\n]{1,300})[:-](\d+)[:-](.*)$")


def extract_grep(out: str) -> Extraction:
    hits: dict[str, list[tuple[str, str]]] = {}
    other = 0
    for ln in out.splitlines():
        m = GREP_HIT.match(ln) or GREP_CTX.match(ln)
        if m:
            hits.setdefault(m.group(1), []).append((m.group(2), m.group(3).strip()))
        elif ln.strip():
            other += 1
    total = sum(len(v) for v in hits.values())
    lines: list[str] = []
    for path, items in list(hits.items())[:8]:
        lines.append(f"{path}:")
        for ln, txt in items[:4]:
            lines.append(f"  {ln}: {txt[:160]}")
        if len(items) > 4:
            lines.append(f"  ... {len(items) - 4} more in this file")
    if len(hits) > 8:
        lines.append(f"... {len(hits) - 8} more files")
    return Extraction("grep", f"{total} matches in {len(hits)} files", [Section(0, "matches", "\n".join(lines))])


# --------------------------------------------------------------------------- #
# file reads / listings / git
# --------------------------------------------------------------------------- #


def extract_read(out: str) -> Extraction:
    lines = out.splitlines()
    if len(lines) <= 60:
        return Extraction("read", f"{len(lines)} lines", [Section(0, "content", out)])
    head = "\n".join(lines[:40])
    tail = "\n".join(lines[-12:])
    return Extraction(
        "read",
        f"{len(lines)} lines",
        [Section(0, "content", head + f"\n... ({len(lines) - 52} lines omitted) ...\n" + tail)],
    )


def extract_list(out: str) -> Extraction:
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if len(lines) <= 40:
        return Extraction("list", f"{len(lines)} entries", [Section(0, "entries", "\n".join(lines))])
    return Extraction(
        "list",
        f"{len(lines)} entries",
        [Section(0, "entries", "\n".join(lines[:40]) + f"\n... ({len(lines) - 40} more)")],
    )


def extract_git(out: str, sub: str = "") -> Extraction:
    """`git diff`/`show` keep only hunks; status/log/branch output is itself the signal."""
    lines = out.splitlines()
    if sub in {"status", "log", "branch", "stash", "blame"} or len(lines) <= 60:
        return Extraction("git", f"{len(lines)} lines", [Section(0, "content", "\n".join(lines[:60]))])
    if "@@" not in out and "diff --git" not in out:
        return extract_read(out)
    files = [ln for ln in lines if ln.startswith(("diff --git", "+++ ", "--- ", "@@"))]
    hunks = [ln for ln in lines if ln.startswith(("@@", "+", "-"))]
    text = "\n".join(files[:20]) + "\n" + "\n".join(hunks[:40])
    return Extraction("git diff", f"{len(lines)} lines, {len(hunks)} changed", [Section(0, "diff", text)])


def _git_sub(command: str) -> str:
    for seg in re.split(r"\|\||&&|;|\|", command):
        m = re.search(r"(?:^|[\s;&|])git\s+([a-z-]+)", seg)
        if m:
            return m.group(1)
    return ""


# --------------------------------------------------------------------------- #
# generic
# --------------------------------------------------------------------------- #

SIGNAL = re.compile(
    r"(error|Error|ERROR|Traceback|Exception|FAILED|assert|not found|No such file|denied|undefined|undefined reference)",
)


def extract_generic(out: str) -> Extraction:
    lines = out.splitlines()
    if len(lines) <= 30:
        return Extraction("generic", f"{len(lines)} lines", [Section(0, "output", out)])
    signal = [ln for ln in lines if SIGNAL.search(ln)]
    sections: list[Section] = []
    if signal:
        sections.append(Section(0, "error lines", "\n".join(signal[:20])))
    head = "\n".join(lines[:20])
    tail = "\n".join(lines[-10:])
    sections.append(Section(1, "context", head + f"\n... ({max(0, len(lines) - 30)} lines omitted) ...\n" + tail))
    return Extraction("generic", f"{len(lines)} lines", sections)


# --------------------------------------------------------------------------- #
# dispatch
# --------------------------------------------------------------------------- #


def extract(command: str, out: str) -> Extraction:
    kind = classify(command)
    cleaned = collapse_repeats(out)
    if kind == "pytest":
        return _with_cleaned(extract_pytest(cleaned), cleaned)
    tb = extract_traceback(cleaned)
    if tb and kind in {"pyrun", "generic", "build"}:
        tb.sections.append(Section(3, "pre-tail", "\n".join(cleaned.splitlines()[-6:])))
        return _with_cleaned(tb, cleaned)
    if kind == "pyrun":
        return _with_cleaned(tb or extract_generic(cleaned), cleaned)
    if kind == "grep":
        return _with_cleaned(extract_grep(cleaned), cleaned)
    if kind == "read":
        return _with_cleaned(extract_read(cleaned), cleaned)
    if kind == "list":
        return _with_cleaned(extract_list(cleaned), cleaned)
    if kind == "gitdiff":
        return _with_cleaned(extract_git(cleaned, _git_sub(command) or "diff"), cleaned)
    if kind == "git":
        return _with_cleaned(extract_git(cleaned, _git_sub(command)), cleaned)
    if kind == "build":
        e = extract_generic(cleaned)
        e.kind = "build"
        return _with_cleaned(e, cleaned)
    return _with_cleaned(extract_generic(cleaned), cleaned)


def _with_cleaned(e: Extraction, cleaned: str) -> Extraction:
    e.cleaned = cleaned
    return e
