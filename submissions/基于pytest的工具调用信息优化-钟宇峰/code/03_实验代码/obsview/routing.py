"""Recognize one pytest invocation and verify its output without executing shell text."""
from __future__ import annotations

import re
import shlex
from dataclasses import dataclass

from obsview.evidence import parse

# Only quiet setup is allowed. A leading pwd is preserved explicitly.
_CD = re.compile(
    r"""^cd\s+(?:"[^"`;&|]*"|'[^';&|]*'|[^\s;&|<>`]+)"""
    r"""(?:\s+2>/dev/null\s*\|\|\s*cd\s+(?:\.|"\$\(pwd\)"))?\s*(?:&&|;)\s*"""
)
_PIPE = re.compile(r"\s*\|\s*(head|tail)\s+-(?:n\s*)?([1-9]\d{0,6})\s*$")
_END = re.compile(
    r"=*\s*[1-9]\d* failed(?:, \d+ (?:passed|skipped|deselected|xfailed|xpassed|warnings?))*"
    r"(?: in [\d.]+s(?: \([\d:]+\))?)?\s*=*"
)
_BANNER = re.compile(r"^=+ FAILURES =+\s*$", re.M)
_CHAIN = re.compile(
    r"^(?:During handling of the above exception|The above exception was the direct cause)", re.M
)


@dataclass(frozen=True)
class Decision:
    reason: str
    prefix: str = ""
    pipeline: bool = False

    @property
    def matched(self) -> bool:
        return self.reason == "complete"


def _pytest_command(text: str) -> bool:
    # No arbitrary shell evaluation, secondary command, input or output files.
    if re.search(r"[;&|<>`$\n\r]", text):
        return False
    try:
        args = shlex.split(text)
    except ValueError:
        return False
    while args and re.match(r"^[A-Za-z_]\w*=", args[0]):
        args.pop(0)
    if not args:
        return False
    if re.fullmatch(r"python(?:\d+(?:\.\d+)?)?", args[0].split("/")[-1]) and args[1:2] == ["-m"]:
        args = args[2:]
    return bool(args and args[0].split("/")[-1] in {"pytest", "py.test"})


def decide(command: str, raw: str, rc: int, exception: str) -> Decision:
    if "pytest" not in command and "py.test" not in command:
        return Decision("other")
    if exception or rc not in (0, 1):
        return Decision("execution_error")
    if not raw.strip():
        return Decision("empty")
    cmd = command.strip()
    if "\n" in cmd or "\r" in cmd:
        return Decision("mixed_command")
    cmd = _CD.sub("", cmd, count=1)
    pwd = re.match(r"^pwd\s*(?:;|&&)\s*", cmd)
    if pwd:
        cmd = cmd[pwd.end():]
    pipe = _PIPE.search(cmd)
    if pipe:
        cmd = cmd[:pipe.start()]
    cmd = re.sub(r"\s+2>&1\s*$", "", cmd)
    if not _pytest_command(cmd):
        return Decision("mixed_command")
    prefix = ""
    body = raw
    if pwd:
        path, sep, body = raw.partition("\n")
        if not sep or not path.startswith("/"):
            return Decision("missing_pwd")
        prefix = path + sep
    lines = body.splitlines()
    if not lines or not _END.fullmatch(lines[-1]):
        return Decision("no_failure_summary")
    if not pipe and rc != 1:
        return Decision("status_conflict")
    # N lines could mean the first or last lines were removed. Never guess.
    if pipe and len(lines) >= int(pipe[2]):
        return Decision("pipe_limit")
    return validate_body(body, cmd, prefix, bool(pipe))


def validate_body(body: str, cmd: str = "", prefix: str = "", pipe: bool = False) -> Decision:
    """Check a complete pytest report independently of the process that printed it."""
    lines = body.splitlines()
    if not lines or not _END.fullmatch(lines[-1]):
        return Decision("no_failure_summary")
    progress = re.match(r"^(?:[.FEsxXS]+(?:\s|$)|=+ (?:test session starts|FAILURES) =+)", body)
    # With capture disabled, printed values can immediately follow progress dots.
    uncaptured = re.search(r"(?:^|\s)(?:-s|--capture=no)(?:\s|$)", cmd)
    if not progress and not (uncaptured and re.match(r"^[.FEsxXS]{4,}", body)):
        return Decision("missing_start")
    if len(_BANNER.findall(body)) != 1 or body.count("test session starts") > 1:
        return Decision("ambiguous_log")
    # The current parser takes the first error text and last location.
    if _CHAIN.search(body):
        return Decision("chained_exception")
    if parse(body, extended=True) is None:
        return Decision("incomplete_records")
    return Decision("complete", prefix, bool(pipe))
