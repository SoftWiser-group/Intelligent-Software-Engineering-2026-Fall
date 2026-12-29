"""Local pytest pipeline observation for mini-SWE-agent on POSIX systems."""
from __future__ import annotations

import os
import re
import shlex
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from minisweagent.environments.local import LocalEnvironment

from obsview.routing import _CD, _PIPE, _pytest_command


@dataclass(frozen=True)
class TailPlan:
    setup: str
    pytest: str
    tail: str
    lines: int
    pwd: bool

    def instrument(self, directory: Path, tee: str) -> str:
        """Keep the actual tail as the final pipeline stage and record both upstream statuses."""
        status = shlex.quote(str(directory / "status"))
        log = shlex.quote(str(directory / "stdout"))
        copied = shlex.quote(str(directory / "copied"))
        return (
            f'{self.setup}{{ {self.pytest}; printf "%s" "$?" > {status}; }}'
            f' | {{ {shlex.quote(tee)} {log}; printf "%s" "$?" > {copied}; }}'
            f' | {self.tail}'
        )


def plan_tail(command: str) -> TailPlan | None:
    """Match only a single pytest producer followed by an ordinary line-count tail."""
    cmd = command.strip()
    if any(c in cmd for c in ("\n", "\r", "\x00", "\\", "`", "#")):
        return None
    pipe = _PIPE.search(cmd)
    if not pipe or pipe[1] != "tail":
        return None
    left = cmd[:pipe.start()]
    cd = _CD.match(left)
    start = cd.end() if cd else 0
    pwd = re.match(r"pwd\s*(?:;|&&)\s*", left[start:])
    if pwd:
        start += pwd.end()
    setup = left[:start]
    if "$" in setup.replace('"$(pwd)"', "") or any(c in setup.replace('"$(pwd)"', "") for c in "()"):
        return None
    producer = left[start:].strip()
    plain = re.sub(r"\s+2>&1$", "", producer)
    if not _pytest_command(plain) or any(c in plain for c in "(){}"):
        return None
    return TailPlan(setup, producer, cmd[pipe.start():].strip()[1:].strip(), int(pipe[2]), bool(pwd))


class ObsViewLocalEnvironment(LocalEnvironment):
    """Keep original tool output and return code. A verified copy travels separately."""
    max_capture_bytes = 8 * 1024 * 1024

    def execute(self, action: dict, cwd: str = "", *, timeout: int | None = None) -> dict[str, Any]:
        plan = plan_tail(action.get("command", "")) if os.name == "posix" else None
        tee = shutil.which("tee", path=os.defpath) if plan else None
        if not plan or not tee:
            return super().execute(action, cwd, timeout=timeout)

        try:
            workspace = tempfile.TemporaryDirectory(prefix="obsview-tail-")
        except OSError:
            return super().execute(action, cwd, timeout=timeout)
        with workspace as tmp:
            directory = Path(tmp)
            instrumented = dict(action, command=plan.instrument(directory, tee))
            result = super().execute(instrumented, cwd, timeout=timeout)
            # After this point never run the command again, even if capture failed.
            extra = result.setdefault("extra", {})
            if result.get("exception_info") or result["returncode"] != 0:
                extra["capture_reason"] = "pipeline_error"
                return result
            try:
                status = (directory / "status").read_text()
                copied = (directory / "copied").read_text()
                if copied != "0" or not re.fullmatch(r"[0-9]{1,3}", status):
                    extra["capture_reason"] = "copy_error"
                    return result
                with (directory / "stdout").open("rb") as f:
                    data = f.read(self.max_capture_bytes + 1)
            except OSError:
                extra["capture_reason"] = "capture_unavailable"
                return result
            if len(data) > self.max_capture_bytes:
                extra["capture_reason"] = "size_limit"
                return result
            prefix = ""
            tail = result["output"]
            if plan.pwd:
                path, sep, tail = tail.partition("\n")
                if not sep or not path.startswith("/"):
                    extra["capture_reason"] = "missing_pwd"
                    return result
                prefix = path + sep
            # GNU tail counts LF, not all Unicode line separators.
            text = data.decode("utf-8", "replace")
            parts = text.rsplit("\n", plan.lines + int(text.endswith("\n")))
            expected = "\n".join(parts[-(plan.lines + int(text.endswith("\n"))):])
            if expected.replace("\r\n", "\n").replace("\r", "\n") != tail:
                extra["capture_reason"] = "tail_mismatch"
                return result
            full = prefix + text.replace("\r\n", "\n").replace("\r", "\n")
            extra["pytest_capture"] = dict(
                command=plan.setup + plan.pytest, output=full, returncode=int(status),
                tail_lines=plan.lines, truncated=full != result["output"],
            )
            extra["capture_reason"] = "verified"
            return result
