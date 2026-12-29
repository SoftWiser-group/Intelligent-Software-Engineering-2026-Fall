"""Deduplicate observations before routing. Never modify or skip an action."""
from __future__ import annotations

import hashlib
import re

from obsview import tokens as tok
from obsview.evidence import cut, with_context
from obsview.routing import decide, validate_body, _CHAIN, _END, _BANNER
from obsview.render import Renderer, ObsState

_START = re.compile(r'^(?:=+ (?:test session starts|FAILURES) =+|[.FEsxXS]+(?:\s|$))')
_UNIT = re.compile(r'^Ran (\d+) tests? in [\d.]+s$', re.M)
_TRACE = re.compile(r'^Traceback \(most recent call last\):$', re.M)
_FRAME = re.compile(r'^  File ".+", line \d+', re.M)
_ERROR = re.compile(r'^(?:error:|fatal:|.+?: (?:\d+: )?(?:\S+: not found|No module named |Permission denied|command not found))', re.I)


def classify(raw, rc):
    """Require evidence in the output. Never infer test success from an exit code."""
    text = raw.strip()
    lines = text.splitlines()
    if not lines:
        return ""
    matches = _UNIT.findall(text)
    if len(matches) == 1 and re.fullmatch(r'OK(?: \(.+\))?|NO TESTS RAN|FAILED \(.+\)', lines[-1]):
        if matches[0] == '0' and re.fullmatch(r'-+\nRan 0 tests? in [\d.]+s\n\s*(?:NO TESTS RAN|OK)', text):
            return "zero_tests"
        return "unittest"
    if rc and _START.match(text) and text.count("test session starts") <= 1:
        if _END.fullmatch(lines[-1]) and len(_BANNER.findall(text)) == 1:
            return "pytest"
        if re.fullmatch(r'=*\s*\d+ errors?(?:, [^=]*)? in [\d.]+s\s*=*', lines[-1]):
            return "pytest_error"
    if rc and _TRACE.search(text) and _FRAME.search(text):
        return "traceback"
    if rc and _ERROR.match(text):
        return "command_error"
    return ""


def diagnostic(raw, family, rc):
    """Keep source lines, all exception stages and original ordering, without pairing chains."""
    out = [f"[rc={rc} | {family} excerpts]"]
    in_summary = False
    lines = raw.splitlines()
    for i, line in enumerate(lines):
        if re.match(r'^=+ short test summary info =+', line):
            in_summary = True
        if not line.strip():
            continue
        if (in_summary or i == len(lines)-1 or _CHAIN.match(line)
                or re.match(r'^(?:_+ .+ _+|E\s+|>\s+|.+?\.py:\d+:|FAILED |ERROR[: ]|FAIL: |Ran \d+ tests?)', line)
                or _TRACE.match(line) or _FRAME.match(line)
                or re.match(r'^[\w.]+(?:Error|Exception|Interrupt|Exit|Warning):', line)
                or (i and _FRAME.match(lines[i-1]))):
            out.append(line)
    return '\n'.join(out)


def function_index(text: str, limit: int) -> str:
    """Index multi-case reports by function. Preserve full parametrized node IDs below."""
    lines = text.splitlines()
    nodes = [line[7:] for line in lines if line.startswith("FAILED ")]
    if len(nodes) < 2:
        return text
    functions = [node.partition("[")[0].split("::")[-1] for node in nodes]
    if not all(name.isidentifier() for name in functions):
        return text
    index = ["Failed test functions in report order:"]
    index.extend(f"{n}. {name}" for n, name in enumerate(functions, 1))
    result = "\n".join([lines[0], *index, "Failure details:", *lines[1:]])
    return result if tok.count(result) <= limit else text


def render_adaptive(renderer: Renderer, command: str, output: dict, state: ObsState) -> str:
    cfg = renderer.config
    raw = output.get("output") or ""
    rc = output.get("returncode", 0)
    exc = output.get("exception_info") or ""
    if cfg.budget < 1:
        raise ValueError("budget must be positive")
    key = (command, rc, str(exc), hashlib.sha256(raw.encode('utf8', 'surrogatepass')).digest())
    consecutive = state.previous == key
    state.previous = key
    raw_size = tok.count(raw)

    def finish(text, kind, reason, *, routed=False, compressed=False, reminder=False):
        if tok.count(text) > cfg.budget:
            text = cut(text, cfg.budget)
        state.stats.append(dict(raw_tokens=raw_size, view_tokens=tok.count(text),
                                kind=kind, reason=reason, routed=routed,
                                compressed=compressed, reminder=reminder))
        return text

    if cfg.dedup and key in state.adaptive_seen:
        step = state.adaptive_seen[key]
        # Even a silent command may have side effects. Describe only its output.
        message = f"[rc={rc} | same output as step {step}]"
        if consecutive:
            message += " Repeating. Try a different approach."
        return finish(message, "dedup", "identical", reminder=consecutive)
    if cfg.dedup:
        state.adaptive_seen[key] = state.step

    family = "" if exc else classify(raw, rc)
    plain = f"[rc={rc}]\n{raw}"
    if family == "zero_tests":
        return finish(f"[rc={rc} | 0 tests ran] Check test discovery. This does not verify the fix.",
                      "zero_tests", family, routed=True)
    if family == "command_error" and tok.count(plain) <= cfg.budget:
        return finish(plain, "error", family, routed=True)

    # Strict parser works on complete standalone logs, including unknown wrapper commands.
    # A truncated real pipe must still fail the checks.
    decision = decide(output.get("command", command), raw, rc, exc)
    # A successful log reader can display a *failed* earlier test session.
    # Only accept a self-contained report, never infer a pytest exit status.
    recorded = False
    if not exc and rc == 0 and decision.reason in {"other", "mixed_command"} and _START.match(raw) and not _BANNER.match(raw):
        decision = validate_body(raw)
        recorded = decision.matched
    if family == "pytest" and not decision.matched and rc == 1 and "|" not in command:
        decision = validate_body(raw)
    if decision.matched:
        family = "pytest_report" if recorded else "pytest"
        if recorded:
            plain = f"[rc={rc} (reader) | pytest report]\n{raw}"
        if decision.pipeline:
            plain = f"[rc={rc} (pipeline, pytest rc unknown)]\n{raw}"
    if family and family != "command_error":
        n = tok.count(plain)
        if n <= min(512, cfg.budget):
            return finish(plain, "raw", family, routed=True)
        path = renderer._spill(raw, state) if cfg.spill else ""
        if decision.matched and cfg.budget - tok.count(decision.prefix) >= 64:
            status = f"{rc} (pipeline, pytest rc unknown)" if decision.pipeline else rc
            if recorded:
                status = f"{rc} (reader) | pytest report"
            view, kind = with_context(raw[len(decision.prefix):], status,
                                      cfg.budget - tok.count(decision.prefix), path=path)
            text = decision.prefix + view
            if kind in {"compact", "expanded", "context"} and tok.count(text) < n:
                if recorded:
                    text = function_index(text, min(cfg.budget, n - 1))
                return finish(text, kind, family, routed=True, compressed=True)
        # Do not collapse a multi-stage failure to a wrong message/location pair.
        if family in {"pytest", "pytest_error", "traceback", "unittest"}:
            text = diagnostic(raw, family, rc)
            if path:
                text += f"\n[full log: {path}]"
            if tok.count(text) < n and tok.count(text) <= cfg.budget and text.count('\n') >= 3:
                return finish(text, "excerpts", family, routed=True, compressed=True)
        if n <= cfg.budget:
            return finish(plain, "raw", family, routed=True)

    text, kind = renderer.generic(command, output, state)
    return finish(text, kind, "fallback")
