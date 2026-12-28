"""Isolated temp-dir Python execution evaluators + ClarifyCodeBench TKQR/ORA metrics."""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import time
from pathlib import Path
from typing import Any

from .models import EvalResult

# Audited invalid upstream test cases where input violates problem constraints
# (abc392_f requires 1 <= P_i <= i; upstream Cases 17 and 26 violate this).
KNOWN_INVALID_CASE_INDICES: dict[str, set[int]] = {
    "abc392_f": {17, 26},
}

_SENSITIVE_ENV_PREFIXES = (
    "OPENDESIGN_",
    "OPENAI_",
    "ANTHROPIC_",
    "GEMINI_",
    "GOOGLE_API",
    "AZURE_OPENAI",
    "DEEPSEEK_",
    "AWS_SECRET",
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "HF_TOKEN",
)


def _sanitized_env() -> dict[str, str]:
    """Return a copy of os.environ with API keys/tokens stripped for child subprocesses."""
    return {
        k: v
        for k, v in os.environ.items()
        if not any(k.upper().startswith(p) for p in _SENSITIVE_ENV_PREFIXES)
    }


_UNITTEST_HARNESS = textwrap.dedent(
    """\
    import json, sys, traceback, unittest
    import matplotlib
    matplotlib.use("Agg")

    class JsonResult(unittest.TestResult):
        def __init__(self):
            super().__init__()
            self.details = []
            self.case_outcomes = {}
        def addSuccess(self, test):
            super().addSuccess(test)
            self.case_outcomes[test.id()] = True
        def addFailure(self, test, err):
            super().addFailure(test, err)
            self.case_outcomes[test.id()] = False
            self.details.append(f"FAIL {test.id()}: {err[0].__name__}: {err[1]}")
        def addError(self, test, err):
            super().addError(test, err)
            self.case_outcomes[test.id()] = False
            self.details.append(f"ERR {test.id()}: {err[0].__name__}: {err[1]}")
        def addSkip(self, test, reason):
            super().addSkip(test, reason)
            self.case_outcomes[test.id()] = False
            self.details.append(f"SKIP {test.id()}: {reason}")

    result_path = "eval_result.json"
    try:
        sub_ns = {"__name__": "submission"}
        with open("submission.py", "r", encoding="utf-8") as f:
            sol_src = f.read()
        with open("tests_official.py", "r", encoding="utf-8") as f:
            test_src = f.read()
        exec(compile(sol_src, "submission.py", "exec"), sub_ns)
        pre_classes = {id(v) for v in sub_ns.values() if isinstance(v, type)}
        test_ns = dict(sub_ns)
        test_ns["__name__"] = "tests_official"
        exec(compile(test_src, "tests_official.py", "exec"), test_ns)
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        for obj in test_ns.values():
            if (
                isinstance(obj, type)
                and issubclass(obj, unittest.TestCase)
                and obj is not unittest.TestCase
                and id(obj) not in pre_classes
            ):
                suite.addTests(loader.loadTestsFromTestCase(obj))
        res = JsonResult()
        suite.run(res)
        total = res.testsRun
        bad = len(res.failures) + len(res.errors) + len(res.skipped)
        case_results = [
            {"id": cid, "passed": bool(ok)}
            for cid, ok in sorted(res.case_outcomes.items())
        ]
        payload = {
            "total": total,
            "passed": max(0, total - bad),
            "skipped": len(res.skipped),
            "details": res.details[:10],
            "case_results": case_results,
            "error_type": None if bad == 0 else "TestFailure",
        }
    except Exception as exc:
        payload = {
            "total": 0,
            "passed": 0,
            "skipped": 0,
            "details": [f"{type(exc).__name__}: {exc}"],
            "case_results": [],
            "error_type": type(exc).__name__,
        }
    with open(result_path, "w", encoding="utf-8") as out_f:
        json.dump(payload, out_f, ensure_ascii=False)
    """
)


def _normalize_ws(s: str) -> str:
    return "\n".join(line.rstrip() for line in s.strip().splitlines()).strip()


def _is_float_literal(tok: str) -> bool:
    return ("." in tok) or ("e" in tok.lower())


def _outputs_match(actual: str, expected: str, *, float_tol: float = 1e-8) -> bool:
    """Compare stdout strings with whitespace normalization and token-level float tolerance."""
    act_norm = _normalize_ws(actual)
    exp_norm = _normalize_ws(expected)
    if act_norm == exp_norm:
        return True
    act_toks = act_norm.split()
    exp_toks = exp_norm.split()
    if len(act_toks) != len(exp_toks) or not act_toks:
        return False
    for a_tok, e_tok in zip(act_toks, exp_toks):
        if a_tok == e_tok:
            continue
        if _is_float_literal(a_tok) or _is_float_literal(e_tok):
            try:
                a_val = float(a_tok)
                e_val = float(e_tok)
                if math.isfinite(a_val) and math.isfinite(e_val):
                    if abs(a_val - e_val) <= float_tol * max(1.0, abs(e_val)):
                        continue
            except ValueError:
                return False
        return False
    return True


def _expected_test_ids(test_code: str) -> list[str]:
    return re.findall(r"^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(", test_code, flags=re.MULTILINE)


def eval_orchid_bcb(code: str, test_code: str, timeout_sec: float = 12.0) -> EvalResult:
    """Execute generated code against official Orchid-BCB unittest suite in an isolated temp dir."""
    t0 = time.monotonic()
    expected_ids = _expected_test_ids(test_code)
    expected_total = len(expected_ids)
    fallback_cases = [{"id": tid, "passed": False} for tid in expected_ids]

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        (td_path / "submission.py").write_text(code, encoding="utf-8")
        (td_path / "tests_official.py").write_text(test_code, encoding="utf-8")
        (td_path / "runner.py").write_text(_UNITTEST_HARNESS, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-B", "runner.py"],
                cwd=td_path,
                env=_sanitized_env(),
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
            dt = round(time.monotonic() - t0, 3)
            res_file = td_path / "eval_result.json"
            if res_file.exists():
                payload = json.loads(res_file.read_text(encoding="utf-8"))
                raw_total = int(payload["total"])
                total = raw_total or expected_total
                passed = int(payload["passed"])
                details = [str(d)[:300] for d in payload.get("details", [])]
                case_results = payload.get("case_results") or fallback_cases
                if payload.get("error_type") in {"SyntaxError", "IndentationError"}:
                    cat = "SyntaxError"
                elif raw_total == 0:
                    cat = payload.get("error_type") or "SetupError"
                elif passed == total:
                    cat = "Passed"
                else:
                    cat = _classify_failures(details)
                return EvalResult(
                    task_passed=(total > 0 and passed == total),
                    passed_tests=passed,
                    total_tests=total,
                    pass_rate=round(passed / total, 4) if total else 0.0,
                    failure_category=cat,
                    failed_test_details=details,
                    wall_clock_sec=dt,
                    case_results=case_results,
                )
            out = (proc.stdout or "") + "\n" + (proc.stderr or "")
            return EvalResult(
                task_passed=False,
                passed_tests=0,
                total_tests=expected_total,
                pass_rate=0.0,
                failure_category="CrashOrExit",
                failed_test_details=[out.strip()[-400:]],
                wall_clock_sec=dt,
                case_results=fallback_cases,
            )
        except subprocess.TimeoutExpired:
            return EvalResult(
                task_passed=False,
                passed_tests=0,
                total_tests=expected_total,
                pass_rate=0.0,
                failure_category="TimeoutError",
                failed_test_details=[f"Execution exceeded {timeout_sec}s"],
                wall_clock_sec=round(time.monotonic() - t0, 3),
                case_results=fallback_cases,
            )


def _classify_failures(details: list[str]) -> str:
    """Classify unittest failures using structured ERR/FAIL prefixes to avoid message false matches."""
    err_lines = [d for d in details if d.startswith("ERR ")]
    for err_name in (
        "TypeError",
        "ValueError",
        "KeyError",
        "AttributeError",
        "IndexError",
        "ZeroDivisionError",
        "ImportError",
        "NameError",
        "FileNotFoundError",
    ):
        for ln in err_lines:
            if f": {err_name}:" in ln:
                return f"RuntimeError:{err_name}"
    if any(d.startswith("FAIL ") or ": AssertionError:" in d for d in details):
        return "AssertionMismatch"
    if err_lines:
        return "RuntimeError:Other"
    if any(d.startswith("SKIP ") for d in details):
        return "SkippedTest"
    return "ExecutionFailure"


def get_excluded_case_indices(task_key: str) -> set[int]:
    for suffix, indices in KNOWN_INVALID_CASE_INDICES.items():
        if task_key.endswith(suffix):
            return set(indices)
    return set()


def eval_livecodebench(
    code: str,
    test_cases: list[dict[str, Any]],
    *,
    timeout_per_case: float = 3.0,
    float_tol: float = 1e-8,
    excluded_case_indices: set[int] | None = None,
) -> EvalResult:
    """Execute generated stdin/stdout Python program across official LiveCodeBench cases."""
    t0 = time.monotonic()
    excl = excluded_case_indices or set()
    active_cases = [(idx + 1, tc) for idx, tc in enumerate(test_cases) if (idx + 1) not in excl]
    total = len(active_cases)
    empty_cases = [{"id": f"case_{cid}", "passed": False} for cid, _ in active_cases]

    if not code.strip():
        return EvalResult(
            task_passed=False,
            passed_tests=0,
            total_tests=total,
            pass_rate=0.0,
            failure_category="EmptyCode",
            failed_test_details=["Empty code block extracted"],
            wall_clock_sec=0.0,
            case_results=empty_cases,
        )

    with tempfile.TemporaryDirectory() as td:
        sub_path = Path(td) / "solution.py"
        sub_path.write_text(code, encoding="utf-8")
        try:
            compile(code, "solution.py", "exec")
        except SyntaxError as exc:
            return EvalResult(
                task_passed=False,
                passed_tests=0,
                total_tests=total,
                pass_rate=0.0,
                failure_category="SyntaxError",
                failed_test_details=[f"SyntaxError: {exc}"],
                wall_clock_sec=round(time.monotonic() - t0, 3),
                case_results=empty_cases,
            )

        passed = 0
        details: list[str] = []
        cats: list[str] = []
        case_results: list[dict[str, Any]] = []
        child_env = _sanitized_env()

        for cid, tc in active_cases:
            stdin_data = str(tc.get("input", ""))
            expected = str(tc.get("output", ""))
            try:
                proc = subprocess.run(
                    [sys.executable, "-B", str(sub_path)],
                    input=stdin_data,
                    cwd=td,
                    env=child_env,
                    capture_output=True,
                    text=True,
                    timeout=timeout_per_case,
                )
                actual = proc.stdout or ""
                if proc.returncode == 0 and _outputs_match(actual, expected, float_tol=float_tol):
                    passed += 1
                    case_results.append({"id": f"case_{cid}", "passed": True})
                elif proc.returncode != 0:
                    cats.append("RuntimeError")
                    case_results.append({"id": f"case_{cid}", "passed": False})
                    if len(details) < 4:
                        err = (proc.stderr or "").strip().splitlines()[-1:] or ["Non-zero exit"]
                        details.append(f"Case {cid} RE: {err[0][:180]}")
                else:
                    cats.append("WrongAnswer")
                    case_results.append({"id": f"case_{cid}", "passed": False})
                    if len(details) < 4:
                        exp_s = _normalize_ws(expected)[:80]
                        act_s = _normalize_ws(actual)[:80]
                        details.append(f"Case {cid} WA: expected={exp_s!r}, got={act_s!r}")
            except subprocess.TimeoutExpired:
                cats.append("TimeoutError")
                case_results.append({"id": f"case_{cid}", "passed": False})
                if len(details) < 4:
                    details.append(f"Case {cid} TLE (>{timeout_per_case}s)")

        dt = round(time.monotonic() - t0, 3)
        if total > 0 and passed == total:
            cat = "Passed"
        elif cats:
            cat = max(set(cats), key=cats.count)
        else:
            cat = "NoTestCases"

        return EvalResult(
            task_passed=(total > 0 and passed == total),
            passed_tests=passed,
            total_tests=total,
            pass_rate=round(passed / total, 4) if total else 0.0,
            failure_category=cat,
            failed_test_details=details,
            wall_clock_sec=dt,
            case_results=case_results,
        )


def calculate_tkqr(hit_sequence: list[int], total_key_questions: int) -> float:
    """Exact ClarifyCodeBench TKQR formula (fangz-cs/ClarifyCodeBench clarifycodebench/metrics.py)."""
    n = len(hit_sequence)
    if n == 0 or total_key_questions <= 0:
        return 0.0
    dcg = sum(hit / math.log2(i + 2) for i, hit in enumerate(hit_sequence))
    ideal_len = min(n, total_key_questions)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_len))
    return round(dcg / idcg, 6) if idcg else 0.0


def calculate_ora(n_question_turns: int, k_key_questions: int) -> float:
    """Exact ClarifyCodeBench ORA formula (fangz-cs/ClarifyCodeBench clarifycodebench/metrics.py)."""
    sigma = 0.3 if k_key_questions <= 0 else 0.425 * k_key_questions
    return round(math.exp(-((n_question_turns - k_key_questions) ** 2) / (2.0 * sigma**2)), 6)
