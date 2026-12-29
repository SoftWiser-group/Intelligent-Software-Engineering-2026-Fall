"""Dispatch each result once, protect shell metadata, measure and store its model view."""
import re

from ..sources import source_id
from .handlers import build, diff, directory, git, html_output, logs, search, structured, terminal, test_report
from .routing import SHELL_TOOLS, classify

_HANDLERS = {
    "build": build.compress, "diff": diff.compress, "directory": directory.compress,
    "git": git.compress, "html": html_output.compress, "log": logs.compress,
    "search": search.compress, "json": structured.compress, "terminal": terminal.compress,
    "test": test_report.compress,
}
_EXIT = re.compile(r"(?:^|\n)((?:\[(?:exit code: -?\d+|killed by signal: [^\]\n]+|timed out after \d+ms|stopped: [^\]\n]+)\](?:\n|$))+)\Z")
_NOTICE = re.compile(r"^\[(?:sandbox:|output truncated;|some output was dropped|still running after)", re.M | re.I)


def _shell_parts(raw):
    """Keep exit and stream identity intact; compress at most one stream per call."""
    if _NOTICE.search(raw):
        return None
    status = _EXIT.search(raw)
    suffix = ""
    if status:
        suffix = "\n" + status[1].rstrip("\n")
        raw = raw[:status.start()]
    match = re.search(r"(?m)^\[stderr\]\r?\n", raw)
    if not match:
        return "", raw, suffix
    stdout = raw[:match.start()]
    stderr = raw[match.end():]
    if len(stderr) >= len(stdout):
        return stdout + match[0], stderr, suffix
    return "", stdout, "\n" + match[0] + stderr + suffix


def compress_tool(raw, question, budget, counter, *, kind="auto", tool="", command="",
                  pattern="", path="", store=None, overflow="original"):
    """Return model-visible text and a receipt. The caller's structured value stays intact."""
    if not all(isinstance(value, str) for value in (raw, question, kind, tool, command, pattern, path)):
        raise ValueError("expected text for input and routing metadata")
    if type(budget) is not int or budget < 1:
        raise ValueError("tool budget must be a positive integer")
    if kind not in ("auto", "jsonl", *_HANDLERS):
        raise ValueError(f"unknown output format: {kind}")
    if overflow not in ("original", "reference"):
        raise ValueError("overflow must be original or reference")
    original = store.save(raw) if store is not None else source_id(raw)
    reference = "[Original output: " + original + "]"
    if overflow == "reference" and store is None:
        raise ValueError("reference overflow requires an original store")

    input_tokens = counter.text(raw)
    native_web = tool.lower() in {"web_fetch", "web_search"} and (
        raw.startswith("Fetched ") or "External web content follows." in raw[:4096])
    parts = _shell_parts(raw) if tool.lower() in SHELL_TOOLS else ("", raw, "")
    if native_web:
        parts = None
    prefix, body, suffix = parts if parts is not None else ("", raw, "")
    detected, variant = classify(body, tool, command, pattern=pattern, path=path)
    category = detected if kind == "auto" else "json" if kind == "jsonl" else kind
    if kind == "jsonl":
        variant = "jsonl"
    elif category != detected:
        variant = ""
    view, size = raw, input_tokens
    if input_tokens <= budget:
        reason = "within_budget"
    elif parts is None or "\x00" in raw:
        reason = "protected_output"
    elif category is None:
        reason = "unrecognized"
    else:
        reason = "no_safe_view"
        available = budget - counter.text(prefix + suffix)
        if available > 0 and body.strip():
            candidate = _HANDLERS[category](body, question, available, counter,
                                            command=command, tool=tool, variant=variant)
            if candidate and candidate.strip():
                rendered = prefix + candidate + suffix
                measured = counter.text(rendered)
                if measured <= budget and measured < input_tokens:
                    view, size, reason = rendered, measured, "compressed"
    upstream_notice = ("Full grep result stored at:" in raw or "(Showing " in raw
                       or "The complete result could not be saved" in raw)
    if overflow == "reference" and size > budget and reason != "protected_output" and not upstream_notice:
        if tool.lower() in SHELL_TOOLS:
            status = _EXIT.search(raw)
            if status:
                reference += "\n" + status[1].rstrip("\n")
        size = counter.text(reference)
        if size > budget:
            raise ValueError("tool budget cannot hold the stored original locator")
        view, reason = reference, "reference_" + reason
    return {"text": view, "source_id": original, "category": category, "variant": variant or None,
            "reason": reason, "budget": budget, "input_tokens": input_tokens, "output_tokens": size,
            "over_budget": size > budget, "changed": view != raw}
