"""Isolated code execution sandbox (subprocess backend + reserved Docker interface)."""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from acr_service.core.ci_parser import parse_pytest_output

# Executed inside an isolated child Python process with a temporary cwd.
# Matches `src/03_evaluate.py::_SUBPROCESS_RUNNER` semantics.
_UNITTEST_SUBPROCESS_RUNNER = r"""
import builtins
import io
import json
import os
import sys
import traceback
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout

code_path, test_path, result_path = sys.argv[1], sys.argv[2], sys.argv[3]

with open(code_path, "r", encoding="utf-8") as fh:
    candidate_code = fh.read()
with open(test_path, "r", encoding="utf-8") as fh:
    test_code = fh.read()

os.environ["MPLBACKEND"] = "Agg"

module_name = "__test__"
new_module = types.ModuleType(module_name)
new_module.__dict__.update({
    "__builtins__": builtins,
    "__file__": f"{module_name}.py",
    "__package__": None,
    "__doc__": None,
    "sys": sys,
    "os": os,
    "environ": os.environ,
})

result_payload = {
    "status": "fail",
    "passed": 0,
    "tests_run": 0,
    "num_failures": 0,
    "num_errors": 0,
    "error": "",
}

buf = io.StringIO()
try:
    full_code = candidate_code + "\n\n" + test_code
    with redirect_stdout(buf), redirect_stderr(buf):
        compiled = compile(full_code, f"{module_name}.py", "exec")
        exec(compiled, new_module.__dict__)
        sys.modules[module_name] = new_module

        loader = unittest.TestLoader()
        if hasattr(new_module, "TestCases"):
            suite = loader.loadTestsFromTestCase(getattr(new_module, "TestCases"))
        else:
            suite = loader.loadTestsFromModule(new_module)

        test_result = unittest.TestResult()
        suite.run(test_result)

    issues = test_result.failures + test_result.errors
    result_payload["tests_run"] = test_result.testsRun
    result_payload["num_failures"] = len(test_result.failures)
    result_payload["num_errors"] = len(test_result.errors)

    if test_result.testsRun > 0 and len(issues) == 0:
        result_payload["status"] = "pass"
        result_payload["passed"] = 1
    else:
        result_payload["status"] = "fail"
        result_payload["passed"] = 0
        if issues:
            first_test, first_trace = issues[0]
            result_payload["error"] = f"{first_test.id()}:\n{first_trace}"[-1500:]
        else:
            result_payload["error"] = "No unit tests were executed."
except SyntaxError as exc:
    result_payload["status"] = "syntax_error"
    result_payload["error"] = f"SyntaxError: {exc}"
except BaseException:
    result_payload["status"] = "fail"
    result_payload["error"] = traceback.format_exc()[-1500:]

with open(result_path, "w", encoding="utf-8") as fh:
    json.dump(result_payload, fh, ensure_ascii=False)
    fh.flush()
    os.fsync(fh.fileno())

os._exit(0)
"""


@dataclass
class SandboxResult:
    status: str
    passed: int
    tests_run: int
    num_failures: int
    num_errors: int
    error: str
    eval_sec: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "passed": self.passed,
            "tests_run": self.tests_run,
            "num_failures": self.num_failures,
            "num_errors": self.num_errors,
            "error": self.error,
            "eval_sec": self.eval_sec,
        }


def _kill_process_tree(pid: int) -> None:
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
        except Exception:
            pass
    else:
        try:
            os.kill(pid, 9)
        except ProcessLookupError:
            pass


def _detect_test_framework(test_code: str, requested: str = "auto") -> str:
    fw = (requested or "auto").strip().lower()
    if fw in {"unittest", "pytest"}:
        return fw
    if "unittest.TestCase" in test_code or "import unittest" in test_code:
        return "unittest"
    if re.search(r"(?m)^\s*def\s+test_", test_code) or "import pytest" in test_code:
        return "pytest"
    return "unittest"


class SandboxBackend(ABC):
    """Abstract sandbox interface (allows swapping subprocess backend for Docker)."""

    @abstractmethod
    def evaluate(
        self,
        candidate_code: str,
        test_code: str,
        timeout: float = 20.0,
        test_framework: str = "auto",
    ) -> SandboxResult:
        """Execute `test_code` against `candidate_code` and return structured `SandboxResult`."""


class SubprocessSandboxBackend(SandboxBackend):
    """Restricted temporary-directory child Python subprocess sandbox (Windows & POSIX safe)."""

    def __init__(self, python_executable: str | None = None) -> None:
        self.python_executable = python_executable or sys.executable

    def evaluate(
        self,
        candidate_code: str,
        test_code: str,
        timeout: float = 20.0,
        test_framework: str = "auto",
    ) -> SandboxResult:
        start_time = time.perf_counter()

        if not candidate_code or not candidate_code.strip():
            return SandboxResult(
                status="empty",
                passed=0,
                tests_run=0,
                num_failures=0,
                num_errors=0,
                error="Empty extracted code.",
                eval_sec=0.0,
            )

        try:
            ast.parse(candidate_code)
        except SyntaxError as exc:
            return SandboxResult(
                status="syntax_error",
                passed=0,
                tests_run=0,
                num_failures=0,
                num_errors=1,
                error=f"SyntaxError: {exc}",
                eval_sec=round(time.perf_counter() - start_time, 4),
            )

        fw = _detect_test_framework(test_code, test_framework)
        if fw == "pytest":
            return self._evaluate_pytest(candidate_code, test_code, timeout, start_time)
        return self._evaluate_unittest(candidate_code, test_code, timeout, start_time)

    def _build_env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["MPLBACKEND"] = "Agg"
        env["PYTHONIOENCODING"] = "utf-8"
        env["TF_CPP_MIN_LOG_LEVEL"] = "3"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return env

    def _evaluate_unittest(
        self,
        candidate_code: str,
        test_code: str,
        timeout: float,
        start_time: float,
    ) -> SandboxResult:
        with tempfile.TemporaryDirectory(prefix="acr_eval_", ignore_cleanup_errors=True) as tmpdir:
            tmp_path = Path(tmpdir)
            work_dir = tmp_path / "work"
            work_dir.mkdir(parents=True, exist_ok=True)

            runner_file = tmp_path / "_runner.py"
            code_file = tmp_path / "_candidate.py"
            test_file = tmp_path / "_test.py"
            result_file = tmp_path / "_result.json"
            stderr_file = tmp_path / "_stderr.log"

            runner_file.write_text(_UNITTEST_SUBPROCESS_RUNNER, encoding="utf-8")
            code_file.write_text(candidate_code, encoding="utf-8")
            test_file.write_text(test_code, encoding="utf-8")

            with stderr_file.open("wb") as err_fh:
                proc = subprocess.Popen(
                    [self.python_executable, str(runner_file), str(code_file), str(test_file), str(result_file)],
                    cwd=str(work_dir),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=err_fh,
                    env=self._build_env(),
                )
                try:
                    proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                    _kill_process_tree(proc.pid)
                    try:
                        proc.wait(timeout=3)
                    except Exception:
                        pass
                    return SandboxResult(
                        status="timeout",
                        passed=0,
                        tests_run=0,
                        num_failures=0,
                        num_errors=1,
                        error=f"Timed out after {timeout:.1f}s.",
                        eval_sec=round(time.perf_counter() - start_time, 4),
                    )

            elapsed = round(time.perf_counter() - start_time, 4)
            if result_file.exists():
                try:
                    payload = json.loads(result_file.read_text(encoding="utf-8"))
                    return SandboxResult(
                        status=str(payload.get("status", "fail")),
                        passed=int(payload.get("passed", 0)),
                        tests_run=int(payload.get("tests_run", 0)),
                        num_failures=int(payload.get("num_failures", 0)),
                        num_errors=int(payload.get("num_errors", 0)),
                        error=str(payload.get("error", "")),
                        eval_sec=elapsed,
                    )
                except json.JSONDecodeError:
                    pass

            stderr_text = ""
            if stderr_file.exists():
                stderr_text = stderr_file.read_text(encoding="utf-8", errors="replace")[-1500:]
            return SandboxResult(
                status="fail",
                passed=0,
                tests_run=0,
                num_failures=0,
                num_errors=1,
                error=stderr_text or f"Subprocess exited with code {proc.returncode} without result.",
                eval_sec=elapsed,
            )

    def _evaluate_pytest(
        self,
        candidate_code: str,
        test_code: str,
        timeout: float,
        start_time: float,
    ) -> SandboxResult:
        with tempfile.TemporaryDirectory(prefix="acr_pytest_", ignore_cleanup_errors=True) as tmpdir:
            tmp_path = Path(tmpdir)
            combined_test = tmp_path / "test_solution.py"
            combined_test.write_text(candidate_code + "\n\n" + test_code, encoding="utf-8")

            proc = subprocess.Popen(
                [
                    self.python_executable,
                    "-m",
                    "pytest",
                    str(combined_test),
                    "-q",
                    "--tb=short",
                    "--no-header",
                    "-o",
                    "cache_dir=" + str(tmp_path / ".pytest_cache"),
                ],
                cwd=str(tmp_path),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=self._build_env(),
            )
            try:
                stdout_b, stderr_b = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except Exception:
                    pass
                _kill_process_tree(proc.pid)
                return SandboxResult(
                    status="timeout",
                    passed=0,
                    tests_run=0,
                    num_failures=0,
                    num_errors=1,
                    error=f"Timed out after {timeout:.1f}s.",
                    eval_sec=round(time.perf_counter() - start_time, 4),
                )

            elapsed = round(time.perf_counter() - start_time, 4)
            combined_out = (
                stdout_b.decode("utf-8", errors="replace")
                + "\n"
                + stderr_b.decode("utf-8", errors="replace")
            ).strip()
            parsed = parse_pytest_output(combined_out)
            return SandboxResult(
                status=str(parsed["status"]),
                passed=int(parsed["passed"]),
                tests_run=int(parsed["tests_run"]),
                num_failures=int(parsed["num_failures"]),
                num_errors=int(parsed["num_errors"]),
                error=str(parsed["raw_error"]),
                eval_sec=elapsed,
            )


class DockerSandboxBackend(SandboxBackend):
    """Reserved container-isolated sandbox backend interface for hardened production deployments."""

    def __init__(
        self,
        image: str = "python:3.11-slim",
        memory_limit: str = "512m",
        cpus: str = "1.0",
        network_disabled: bool = True,
    ) -> None:
        self.image = image
        self.memory_limit = memory_limit
        self.cpus = cpus
        self.network_disabled = network_disabled

    def evaluate(
        self,
        candidate_code: str,
        test_code: str,
        timeout: float = 20.0,
        test_framework: str = "auto",
    ) -> SandboxResult:
        raise NotImplementedError(
            "DockerSandboxBackend is a reserved production interface. "
            f"Configure Docker daemon with image='{self.image}' or use SubprocessSandboxBackend."
        )
