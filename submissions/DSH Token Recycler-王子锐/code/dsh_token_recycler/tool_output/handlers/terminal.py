"""Reduce terminal redraws while retaining diagnostics and relevant completion records."""
from collections import Counter
import re

from ..packing import ranked_lines


ANSI = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]|\x1b[@-Z\\-_]")
DIAGNOSTIC = re.compile(
    r"\b(?:err(?:or)?|fatal|panic|exception|traceback|fail(?:ed|ure)?|warn(?:ing)?)\b"
    r"|\b\w+(?:Error|Exception)\b|\bcaused by\b|\bexit (?:status|code) [1-9]\d*\b"
    r"|:\d+:\d+:|^\s*(?:at\s+\S|File \"|-->)", re.I,
)

# Capture qualifiers together with the status so redraws like "35% complete"
# and "not yet finished" cannot crowd out the eventual completion.
COMPLETION = re.compile(
    r"(?:(?P<pending>\b(?:not(?:\s+yet)?|never|almost|nearly|to)\b|(?<![\d.])\d{1,2}(?:\.\d+)?\s*%)\s*)?"
    r"(?:\b(?:ok|done|finished|completed?|succeeded|success(?:ful(?:ly)?)?|passed)\b|[✓✔])", re.I,
)
# Keep compound names intact: a result for deploy-11 cannot stand in for deploy-1.
TERM = re.compile(r"[^\W_]+(?:[._-][^\W_]+)*")
QUESTION_NOISE = frozenset(
    "a an and are as at by did do does for from has have in is it of on or the "
    "to was were what when where which who with".split()
)


def _completion_terms(frame, query):
    if query and any(not m["pending"] for m in COMPLETION.finditer(frame)):
        return query.intersection(TERM.findall(frame.casefold()))
    return ()


def compress(raw, question, budget, counter, *, command="", tool="", variant=""):
    cleaned = ANSI.sub("", raw).replace("\r\n", "\n")
    # Unknown controls may be cursor-addressed data or a binary payload.
    if re.search(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]", cleaned):
        return None
    query = set(TERM.findall(question.casefold())) - QUESTION_NOISE
    query = {t for t in query if not COMPLETION.fullmatch(t)}
    lines, important, matches = [], [], {}
    for line in cleaned.split("\n"):
        redraws = line.split("\r")
        for i, frame in enumerate(redraws):
            diagnostic = DIAGNOSTIC.search(frame)
            overlap = _completion_terms(frame, query)
            if not (diagnostic or overlap or i == len(redraws) - 1):
                continue
            if diagnostic:
                important.append(len(lines))
            elif overlap:
                matches[len(lines)] = overlap
            lines.append(frame)
    rendered = "\n".join(lines)
    if counter.text(rendered) <= budget:
        return rendered
    # Give discriminating subject names precedence over fields shared by many jobs.
    frequencies = Counter(t for words in matches.values() for t in words)
    weights = {t: len(matches) // frequency for t, frequency in frequencies.items()}
    completions = sorted(matches, key=lambda i: -sum(weights[t] for t in matches[i]))
    head = range(min(12, len(lines)))
    tail = range(len(lines) - 1, max(-1, len(lines) - 13), -1)
    context = [j for i in important for j in (i + 1, i - 1) if 0 <= j < len(lines)]
    view = ranked_lines(lines, [*important, *completions, *context, *head, *tail], budget, counter)
    if view is None:
        return None
    kept = Counter(view.split("\n"))
    required = Counter(lines[i] for i in [*important, *completions[:1]])
    return view if not required - kept else None
