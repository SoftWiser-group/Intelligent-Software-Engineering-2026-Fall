# ruff: noqa: N999
"""Stage 14: Cross-Domain Generalization on LiveCodeBench (Medium + Hard, n=200).

Validates the Weak-Start End-to-End Multi-Round Adaptive CI Repair framework
(Qwen C0 -> Multi-Round Regret-Aware Repair T_max=4) against the Full-Strong Control
(DeepSeek C0 + DeepSeek T=4) on an out-of-domain, contamination-free algorithmic
benchmark (LiveCodeBench v5+v6 latest 200 Medium+Hard tasks: 2024-11-09 to 2025-04-06).

Strictly read-only on all Phase 1-5 files (`src/01`-`src/13`, `data/multiround/*`,
`results/multiround/*`). Writes exclusively under:
  - Data   : `data/livecodebench/`
  - Output : `results/livecodebench/`

Modes:
  --mode prepare-data   Build latest-200 Medium+Hard metadata snapshot and decoded per-task
                        test suites under `data/livecodebench/tests/`.
  --mode prepare-c0     Generate + locally evaluate C0 (`--c0-model qwen` or `deepseek`).
  --mode collect        Collect multi-round repair trajectories (r=1..4 with Early Exit)
                        for `--track weak_start` (`--model qwen|deepseek`) or
                        `--track full_strong` (`--model deepseek`).
  --mode export         Export Stage-12/13-compatible task-level wide tables and round-level
                        decision step tables, plus error taxonomy & difficulty summaries.
  --mode analyze        Run cross-domain evaluation: Zero-Shot Frozen Transfer (BigCodeBench-Hard
                        -> LiveCodeBench-200), Online Drift-Adaptive Streaming (HAT & Rolling
                        Calibration), In-Domain 5-Fold Nested-CV Upper Bound, Table 7 vs Legacy,
                        1,000x Matched-Ratio Random, Cost-Ratio Sensitivity, and 300-dpi plots.
  --mode live-routed    Execute real end-to-end live hybrid trajectory on LiveCodeBench-200
                        starting from Qwen C0 using the frozen BigCodeBench-Hard router artifact.
"""

from __future__ import annotations

import argparse
import base64
import importlib.util
import json
import os
import pickle
import re
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
from tqdm import tqdm

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import (
    DATA_DIR,
    RESULTS_DIR,
    append_jsonl_record,
    call_chat_completion,
    create_openai_client,
    extract_python_code,
    load_completed_task_ids,
    load_jsonl,
    load_model_config,
    sanitize_model_tag,
    write_jsonl,
)

LCB_DATA_ROOT = DATA_DIR / "livecodebench"
LCB_RAW_DIR = LCB_DATA_ROOT / "raw"
LCB_TESTS_DIR = LCB_DATA_ROOT / "tests"
LCB_META_PATH = LCB_DATA_ROOT / "lcb_mh200_meta.jsonl"
LCB_WEAK_DIR = LCB_DATA_ROOT / "weak_start"
LCB_STRONG_DIR = LCB_DATA_ROOT / "full_strong"
LCB_RESULTS_DIR = RESULTS_DIR / "livecodebench"


def _load_mod(name: str, rel_path: str):
    path = PROJECT_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S03 = _load_mod("stage03_eval", "src/03_evaluate.py")
S11 = _load_mod("stage11_mr", "src/11_multiround_repair.py")
S12 = _load_mod("stage12_ana", "src/12_analyze_multiround_routing.py")
S13 = _load_mod("stage13_e2e", "src/13_weak_start_e2e.py")

_kill_process_tree = S03._kill_process_tree
compute_usd_cost = S11.compute_usd_cost
compute_ci_diagnostics = S11.compute_ci_diagnostics
compute_progress_features = S11.compute_progress_features
build_multiround_repair_messages = S11.build_multiround_repair_messages
load_trajectory_index = S11.load_trajectory_index
predict_router_proba = S11.predict_router_proba
STATIC_FEATURE_COLS = S11.STATIC_FEATURE_COLS

mcnemar_exact = S12.mcnemar_exact
configure_plot_style = S12.configure_plot_style
simulate_multiround_policy = S12.simulate_multiround_policy
matched_ratio_random_eval = S12.matched_ratio_random_eval
compute_random_pareto_band = S12.compute_random_pareto_band
evaluate_router_hard_and_holdout = S12.evaluate_router_hard_and_holdout
run_online_drift_streaming = S12.run_online_drift_streaming
_reprice_cost = S12._reprice_cost
_format_e2e_row = S13._format_e2e_row


# ==============================================================================
# Prompts (Official LiveCodeBench style: functional vs stdin/stdout)
# ==============================================================================

LCB_GEN_SYSTEM_PROMPT = (
    "You are an expert competitive programmer and Python software engineer. "
    "Solve the given algorithmic problem accurately and efficiently (paying close attention "
    "to time/space complexity and edge cases). "
    "Output a complete, self-contained Python 3 solution wrapped inside a single "
    "```python ... ``` code block."
)

LCB_REPAIR_SYSTEM_PROMPT = (
    "You are an expert competitive programmer and Python engineer performing iterative "
    "CI-guided bug repair.\n"
    "Inspect the problem specification, the current candidate implementation, the latest "
    "test failure diagnostic (Wrong Answer / Runtime Error / Timeout), and the concise "
    "history of previous repair attempts.\n"
    "Rules:\n"
    "1. Satisfy EVERY requirement and constraint in the problem specification (algorithmic "
    "complexity, modular arithmetic, edge cases, and exact I/O or function signature).\n"
    "2. Fix the root cause revealed by the failing test — do NOT hardcode test cases.\n"
    "3. Avoid repeating previously ineffective edits, and do NOT break tests that already pass.\n"
    "4. Preserve the exact required interface (either `class Solution` method signature or "
    "standard input/output).\n\n"
    "Be concise: write at most 2-3 brief sentences summarizing your fix (or no prose), "
    "followed immediately by the complete, self-contained repaired Python 3 code inside a "
    "single ```python ... ``` code block."
)


def build_lcb_instruct_prompt(task: dict[str, Any]) -> str:
    """Build a clear, self-contained prompt matching official LiveCodeBench format."""
    title = str(task.get("question_title", "")).strip()
    content = str(task.get("question_content", "")).strip()
    starter = str(task.get("starter_code", "") or "").strip()
    testtype = str(task.get("testtype", "stdin"))
    func_name = str(task.get("entry_point", "") or "").strip()

    header = f"### Problem: {title}\n\n{content}\n\n"
    if testtype == "functional" and starter:
        return (
            f"{header}"
            "### Required Interface (LeetCode Functional Mode)\n"
            f"Implement the method `{func_name}` inside `class Solution` using the exact starter code below:\n"
            f"```python\n{starter}\n```\n"
            "Output the complete, self-contained Python 3 code (including `class Solution` and any imports) "
            "inside a single ```python ... ``` code block."
        )
    return (
        f"{header}"
        "### Required Interface (Standard Input / Standard Output)\n"
        "Write a complete, self-contained Python 3 program that reads from standard input (`sys.stdin` / `input()`) "
        "and prints the exact answer to standard output (`print()`).\n"
        "Output the complete Python 3 program inside a single ```python ... ``` code block."
    )


def build_lcb_c0_messages(task: dict[str, Any]) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": LCB_GEN_SYSTEM_PROMPT},
        {"role": "user", "content": task["instruct_prompt"]},
    ]


# ==============================================================================
# Isolated Windows-Safe LiveCodeBench Evaluator (Functional + Stdin/Stdout)
# ==============================================================================

_LCB_SUBPROCESS_RUNNER = r"""
import builtins
import copy
import io
import json
import math
import os
import sys
import time
import traceback
from contextlib import redirect_stderr, redirect_stdout

# Competitive programming safety limits
sys.setrecursionlimit(200000)
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

code_path, tests_path, result_path, progress_path, soft_budget_s = (
    sys.argv[1],
    sys.argv[2],
    sys.argv[3],
    sys.argv[4],
    float(sys.argv[5]),
)

with open(code_path, "r", encoding="utf-8") as fh:
    candidate_code = fh.read()
with open(tests_path, "r", encoding="utf-8") as fh:
    test_bundle = json.load(fh)

testtype = test_bundle["testtype"]
func_name = test_bundle.get("func_name", "")
cases = test_bundle["cases"]
total_cases = len(cases)

result_payload = {
    "status": "fail",
    "passed": 0,
    "tests_run": total_cases,
    "tests_executed": 0,
    "num_passed": 0,
    "num_failures": 0,
    "num_errors": 0,
    "error": "",
}


def _trunc(text, limit=260):
    s = str(text)
    if len(s) <= limit:
        return s
    return s[:limit] + f"... [len={len(s)}]"


def _write_result():
    with open(result_path, "w", encoding="utf-8") as fh:
        json.dump(result_payload, fh, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())


def _log_prog(tag):
    with open(progress_path, "a", encoding="utf-8") as fh:
        fh.write(tag + "\n")
        fh.flush()


def _compare_stdio(actual_raw, expected_raw):
    act_lines = [ln.rstrip() for ln in actual_raw.replace("\r\n", "\n").splitlines()]
    exp_lines = [ln.rstrip() for ln in expected_raw.replace("\r\n", "\n").splitlines()]
    while act_lines and act_lines[-1] == "":
        act_lines.pop()
    while exp_lines and exp_lines[-1] == "":
        exp_lines.pop()
    if act_lines == exp_lines:
        return True
    act_toks = actual_raw.split()
    exp_toks = expected_raw.split()
    if len(act_toks) != len(exp_toks):
        return False
    for a, e in zip(act_toks, exp_toks):
        if a == e:
            continue
        try:
            fa, fe = float(a), float(e)
            if not math.isclose(fa, fe, rel_tol=1e-5, abs_tol=1e-5):
                return False
        except Exception:
            return False
    return True


def _compare_functional(actual, expected):
    if actual == expected:
        return True
    if isinstance(actual, tuple) and isinstance(expected, list):
        return _compare_functional(list(actual), expected)
    if isinstance(actual, list) and isinstance(expected, list):
        if len(actual) != len(expected):
            return False
        return all(_compare_functional(a, e) for a, e in zip(actual, expected))
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        if isinstance(actual, bool) or isinstance(expected, bool):
            return actual is expected
        return math.isclose(float(actual), float(expected), rel_tol=1e-5, abs_tol=1e-5)
    return False


class _FakeStdin(io.StringIO):
    def __init__(self, text):
        super().__init__(text)
        self.buffer = io.BytesIO(text.encode("utf-8"))


if not candidate_code.strip():
    result_payload["status"] = "empty"
    result_payload["num_errors"] = total_cases
    result_payload["error"] = "ValueError: Empty candidate solution."
    _write_result()
    os._exit(0)

# Compile candidate first to catch SyntaxError immediately
try:
    compiled = compile(candidate_code, "__solution__.py", "exec")
except SyntaxError as exc:
    result_payload["status"] = "syntax_error"
    result_payload["num_errors"] = total_cases
    result_payload["error"] = f"SyntaxError: {exc}"
    _write_result()
    os._exit(0)

t_start = time.perf_counter()
first_error_msg = ""
first_error_is_timeout = False

if testtype == "functional":
    # Preload standard LeetCode typing & algorithm helper namespace (matches official LCB)
    preload_src = (
        "from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Set, Tuple, Union\n"
        "import bisect, collections, functools, heapq, itertools, math, operator, re, string, sys\n"
        "from bisect import bisect_left, bisect_right, insort\n"
        "from collections import Counter, defaultdict, deque, OrderedDict\n"
        "from functools import cache, cmp_to_key, lru_cache, reduce\n"
        "from heapq import heappop, heappush, heapify, nlargest, nsmallest\n"
        "from itertools import accumulate, combinations, permutations, product\n"
        "from math import ceil, comb, floor, gcd, inf, isqrt, lcm, log, log2, perm, sqrt\n"
    )
    ns = {"__name__": "__solution__", "__builtins__": builtins}
    try:
        exec(preload_src, ns)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            exec(compiled, ns)
    except BaseException:
        result_payload["status"] = "fail"
        result_payload["num_errors"] = total_cases
        result_payload["error"] = f"test_load:\n{traceback.format_exc()}"[-1500:]
        _write_result()
        os._exit(0)

    sol_cls = ns.get("Solution")
    top_fn = ns.get(func_name) if func_name else None
    if sol_cls is None and top_fn is None:
        result_payload["status"] = "fail"
        result_payload["num_errors"] = total_cases
        result_payload["error"] = f"AttributeError: Missing class Solution or function '{func_name}'."
        _write_result()
        os._exit(0)

    for idx, tc in enumerate(cases, start=1):
        if time.perf_counter() - t_start > soft_budget_s:
            rem = total_cases - (idx - 1)
            result_payload["num_errors"] += rem
            first_error_is_timeout = True
            if not first_error_msg:
                first_error_msg = (
                    f"test_case_{idx} ({tc['split']}):\n"
                    f"TimeoutError: Timed out after {soft_budget_s:.1f}s "
                    f"(passed {result_payload['num_passed']}/{idx - 1} prior tests)\n"
                    f"Input (preview): {_trunc(tc['input'])}"
                )
            break
        result_payload["tests_executed"] += 1
        try:
            raw_lines = [ln for ln in tc["input"].splitlines() if ln.strip() != ""]
            args = [json.loads(ln) for ln in raw_lines]
            expected = json.loads(tc["output"])
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                if sol_cls is not None:
                    inst = sol_cls()
                    fn = getattr(inst, func_name)
                else:
                    fn = top_fn
                actual = fn(*copy.deepcopy(args))
            if _compare_functional(actual, expected):
                result_payload["num_passed"] += 1
                _log_prog("P")
            else:
                result_payload["num_failures"] += 1
                _log_prog("F")
                if not first_error_msg:
                    first_error_msg = (
                        f"test_case_{idx} ({tc['split']}):\n"
                        f"AssertionError: Wrong Answer on test case #{idx} ({tc['split']})\n"
                        f"Input: {_trunc(tc['input'])}\n"
                        f"Expected: {_trunc(expected)}\n"
                        f"Actual: {_trunc(actual)}"
                    )
        except BaseException:
            result_payload["num_errors"] += 1
            _log_prog("E")
            if not first_error_msg:
                tb = traceback.format_exc()[-1100:]
                first_error_msg = (
                    f"test_case_{idx} ({tc['split']}):\n"
                    f"Input: {_trunc(tc['input'], 180)}\n"
                    f"{tb}"
                )
else:
    # stdin / stdout mode (AtCoder)
    orig_stdin = sys.stdin
    orig_stdout = sys.stdout
    orig_stderr = sys.stderr
    for idx, tc in enumerate(cases, start=1):
        if time.perf_counter() - t_start > soft_budget_s:
            rem = total_cases - (idx - 1)
            result_payload["num_errors"] += rem
            first_error_is_timeout = True
            if not first_error_msg:
                first_error_msg = (
                    f"test_case_{idx} ({tc['split']}):\n"
                    f"TimeoutError: Timed out after {soft_budget_s:.1f}s "
                    f"(passed {result_payload['num_passed']}/{idx - 1} prior tests)\n"
                    f"Input (preview): {_trunc(tc['input'])}"
                )
            break
        result_payload["tests_executed"] += 1
        fake_in = _FakeStdin(tc["input"])
        fake_out = io.StringIO()
        fake_err = io.StringIO()
        ns = {"__name__": "__main__", "__builtins__": builtins}
        sys.stdin = fake_in
        sys.stdout = fake_out
        sys.stderr = fake_err
        try:
            try:
                exec(compiled, ns)
            except SystemExit as se:
                if se.code not in (None, 0):
                    raise RuntimeError(f"Non-zero SystemExit({se.code})") from se
            actual_str = fake_out.getvalue()
            if _compare_stdio(actual_str, tc["output"]):
                result_payload["num_passed"] += 1
                _log_prog("P")
            else:
                result_payload["num_failures"] += 1
                _log_prog("F")
                if not first_error_msg:
                    first_error_msg = (
                        f"test_case_{idx} ({tc['split']}):\n"
                        f"AssertionError: Wrong Answer on test case #{idx} ({tc['split']})\n"
                        f"Input: {_trunc(tc['input'])}\n"
                        f"Expected: {_trunc(tc['output'])}\n"
                        f"Actual: {_trunc(actual_str)}"
                    )
        except BaseException:
            result_payload["num_errors"] += 1
            _log_prog("E")
            if not first_error_msg:
                tb = traceback.format_exc()[-1100:]
                first_error_msg = (
                    f"test_case_{idx} ({tc['split']}):\n"
                    f"Input: {_trunc(tc['input'], 180)}\n"
                    f"{tb}"
                )
        finally:
            sys.stdin = orig_stdin
            sys.stdout = orig_stdout
            sys.stderr = orig_stderr

if total_cases > 0 and result_payload["num_passed"] == total_cases:
    result_payload["status"] = "pass"
    result_payload["passed"] = 1
    result_payload["error"] = ""
else:
    result_payload["passed"] = 0
    if first_error_is_timeout and result_payload["num_failures"] == 0 and result_payload["num_errors"] > 0:
        result_payload["status"] = "timeout"
    else:
        result_payload["status"] = "fail"
    result_payload["error"] = first_error_msg[-1500:]

_write_result()
os._exit(0)
"""


def evaluate_lcb_solution(
    candidate_code: str,
    tests_json_path: Path,
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Execute a LiveCodeBench candidate solution in an isolated Windows-safe subprocess."""
    t0 = time.perf_counter()
    if not candidate_code or not candidate_code.strip():
        return {
            "status": "empty",
            "passed": 0,
            "tests_run": 0,
            "num_failures": 0,
            "num_errors": 1,
            "error": "ValueError: Empty candidate solution.",
            "eval_sec": round(time.perf_counter() - t0, 4),
        }

    soft_budget = max(3.0, float(timeout) - 2.5)
    with tempfile.TemporaryDirectory(prefix="lcb_eval_") as tmpdir:
        tmp = Path(tmpdir)
        code_path = tmp / "candidate.py"
        runner_path = tmp / "runner.py"
        result_path = tmp / "result.json"
        prog_path = tmp / "progress.log"

        code_path.write_text(candidate_code, encoding="utf-8")
        runner_path.write_text(_LCB_SUBPROCESS_RUNNER, encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        proc = subprocess.Popen(
            [
                sys.executable,
                str(runner_path),
                str(code_path),
                str(tests_json_path),
                str(result_path),
                str(prog_path),
                f"{soft_budget:.2f}",
            ],
            cwd=tmpdir,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        try:
            _, stderr_out = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_process_tree(proc.pid)
            try:
                proc.communicate(timeout=2)
            except Exception:
                pass
            # Recover exact progress counts before timeout!
            n_pass = n_fail = n_err = 0
            if prog_path.exists():
                for ln in prog_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if ln == "P":
                        n_pass += 1
                    elif ln == "F":
                        n_fail += 1
                    elif ln == "E":
                        n_err += 1
            try:
                total_cases = int(json.loads(tests_json_path.read_text(encoding="utf-8"))["n_cases"])
            except Exception:
                total_cases = max(1, n_pass + n_fail + n_err + 1)
            rem_err = max(1, total_cases - n_pass - n_fail)
            return {
                "status": "timeout",
                "passed": 0,
                "tests_run": total_cases,
                "num_failures": n_fail,
                "num_errors": rem_err,
                "error": (
                    f"TimeoutError: Timed out after {timeout:.1f}s on test case #{n_pass + n_fail + n_err + 1} "
                    f"(passed {n_pass}/{total_cases} tests before hang)"
                ),
                "eval_sec": round(time.perf_counter() - t0, 4),
            }

        eval_sec = round(time.perf_counter() - t0, 4)
        if result_path.exists():
            try:
                payload = json.loads(result_path.read_text(encoding="utf-8"))
                payload["eval_sec"] = eval_sec
                return payload
            except Exception as exc:
                return {
                    "status": "fail",
                    "passed": 0,
                    "tests_run": 0,
                    "num_failures": 0,
                    "num_errors": 1,
                    "error": f"RuntimeError: Corrupt evaluator output ({exc})",
                    "eval_sec": eval_sec,
                }

        return {
            "status": "fail",
            "passed": 0,
            "tests_run": 0,
            "num_failures": 0,
            "num_errors": 1,
            "error": f"RuntimeError: Evaluator subprocess exited with code {proc.returncode}: {(stderr_out or '')[-800:]}",
            "eval_sec": eval_sec,
        }


def compute_lcb_ci_diagnostics(
    passed: int,
    status: str,
    raw_error: str,
    tests_run: int,
    num_failures: int,
    num_errors: int,
    max_trace_chars: int = 1000,
) -> dict[str, Any]:
    """Compute Stage-11-compatible CI diagnostics with LCB test-name & solution-frame awareness."""
    diag = compute_ci_diagnostics(
        passed=passed,
        status=status,
        raw_error=raw_error,
        tests_run=tests_run,
        num_failures=num_failures,
        num_errors=num_errors,
        max_trace_chars=max_trace_chars,
    )
    if int(passed) == 0:
        err = raw_error or ""
        m_tc = re.search(r"(test_case_\d+)", err)
        if m_tc and diag["failed_test_name"] == "unknown":
            diag["failed_test_name"] = m_tc.group(1)
        if "__solution__.py" in err:
            diag["has_task_func_frame"] = 1
    return diag


def build_lcb_r0_record(
    split: str,
    model_tag: str,
    task_id: str,
    raw_rec: dict[str, Any],
    ev_rec: dict[str, Any],
    c0_model_alias: str,
) -> dict[str, Any]:
    """Build standardized Round-0 trajectory record matching Stage 11/13 schema."""
    passed = int(ev_rec["r0_pass"])
    status = str(ev_rec["r0_status"])
    raw_err = str(ev_rec.get("r0_error", ""))
    tr = int(ev_rec.get("r0_tests_run", 0))
    nf = int(ev_rec.get("r0_num_failures", 0))
    ne = int(ev_rec.get("r0_num_errors", 0))

    diag = compute_lcb_ci_diagnostics(
        passed=passed,
        status=status,
        raw_error=raw_err,
        tests_run=tr,
        num_failures=nf,
        num_errors=ne,
    )
    prog = compute_progress_features(
        prev_rec=None,
        curr_diag=diag,
        curr_passed=passed,
        curr_code=str(raw_rec.get("extracted_code", "")),
    )
    ptok = int(raw_rec.get("prompt_tokens", 0))
    ctok = int(raw_rec.get("completion_tokens", 0))
    ttok = int(raw_rec.get("total_tokens", ptok + ctok))
    return {
        "task_id": task_id,
        "split": split,
        "model_tag": model_tag,
        "round_idx": 0,
        "round_model_alias": c0_model_alias,
        "round_model_name": str(raw_rec.get("model_name", c0_model_alias)),
        "round_thinking": "disabled",
        "is_bootstrapped": True,
        "reverted_to_best": False,
        "source_round_idx": -1,
        "passed": passed,
        "status": status,
        "early_exit": bool(passed == 1),
        "prompt_tokens": ptok,
        "completion_tokens": ctok,
        "reasoning_tokens": 0,
        "total_tokens": ttok,
        "cost_usd": float(compute_usd_cost(c0_model_alias, ptok, ctok)),
        "latency_sec": float(raw_rec.get("latency_sec", 0.0)),
        "eval_sec": float(ev_rec.get("r0_eval_sec", 0.0)),
        "finish_reason": raw_rec.get("finish_reason"),
        "extracted_code": str(raw_rec.get("extracted_code", "")),
        "raw_error": raw_err,
        **diag,
        **prog,
        "timestamp": str(raw_rec.get("timestamp", datetime.now(UTC).isoformat())),
    }


def build_lcb_repair_messages(
    instruct_prompt: str,
    history: list[dict[str, Any]],
    next_round_idx: int,
    max_trace_chars: int = 1000,
) -> tuple[list[dict[str, str]], dict[str, Any], bool]:
    """Reuse Stage 11 multi-round rollback & history structure with LCB system prompt."""
    messages, base_rec, reverted = build_multiround_repair_messages(
        instruct_prompt=instruct_prompt,
        history=history,
        next_round_idx=next_round_idx,
        max_trace_chars=max_trace_chars,
    )
    messages[0]["content"] = LCB_REPAIR_SYSTEM_PROMPT
    return messages, base_rec, reverted


# ==============================================================================
# Mode 1: Prepare LiveCodeBench Medium+Hard 200 Dataset & Decoded Per-Task Tests
# ==============================================================================


def _decode_test_cases(raw_str: str) -> list[dict[str, Any]]:
    try:
        return json.loads(raw_str)
    except Exception:
        return json.loads(pickle.loads(zlib.decompress(base64.b64decode(raw_str.encode("utf-8")))))


def run_prepare_data(args: argparse.Namespace) -> None:
    LCB_TESTS_DIR.mkdir(parents=True, exist_ok=True)
    raw_files = [LCB_RAW_DIR / "test5.jsonl", LCB_RAW_DIR / "test6.jsonl"]
    for rf in raw_files:
        if not rf.exists():
            raise FileNotFoundError(
                f"Missing LiveCodeBench raw file: {rf}. Download test5.jsonl and test6.jsonl first."
            )

    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for rf in raw_files:
        with rf.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                qid = str(r["question_id"])
                if r.get("difficulty") in {"medium", "hard"} and qid not in seen:
                    seen.add(qid)
                    rows.append(r)

    rows.sort(key=lambda r: (str(r.get("contest_date", "")), str(r["question_id"])))
    n_tasks = int(args.n_tasks)
    selected = rows[-n_tasks:]

    meta_records: list[dict[str, Any]] = []
    bad_json = 0
    for r in tqdm(selected, desc="Preparing LCB-200 tests"):
        qid = str(r["question_id"])
        plat = str(r["platform"]).lower()
        diff = str(r["difficulty"]).lower()
        task_id = f"lcb_{plat}_{qid}"
        meta_obj = json.loads(r.get("metadata") or "{}")
        func_name = str(meta_obj.get("func_name", "") or "").strip()

        pub_cases = _decode_test_cases(r["public_test_cases"])
        priv_cases = _decode_test_cases(r["private_test_cases"])
        testtype = str(pub_cases[0].get("testtype", "stdin")) if pub_cases else ("functional" if func_name else "stdin")

        combined_cases: list[dict[str, str]] = []
        for split_lbl, clist in (("public", pub_cases), ("private", priv_cases)):
            for tc in clist:
                combined_cases.append(
                    {
                        "input": str(tc["input"]),
                        "output": str(tc["output"]),
                        "split": split_lbl,
                    }
                )

        # Quick JSON sanity check for functional cases
        if testtype == "functional":
            for tc in combined_cases[:3]:
                try:
                    for ln in tc["input"].splitlines():
                        if ln.strip():
                            json.loads(ln)
                    json.loads(tc["output"])
                except Exception:
                    bad_json += 1

        t_path = LCB_TESTS_DIR / f"{task_id}.json"
        t_path.write_text(
            json.dumps(
                {
                    "task_id": task_id,
                    "testtype": testtype,
                    "func_name": func_name,
                    "n_public": len(pub_cases),
                    "n_private": len(priv_cases),
                    "n_cases": len(combined_cases),
                    "cases": combined_cases,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        rec = {
            "task_id": task_id,
            "question_id": qid,
            "question_title": str(r.get("question_title", "")),
            "question_content": str(r.get("question_content", "")),
            "platform": plat,
            "difficulty": diff,
            "contest_id": str(r.get("contest_id", "")),
            "contest_date": str(r.get("contest_date", "")),
            "starter_code": str(r.get("starter_code", "") or ""),
            "testtype": testtype,
            "entry_point": func_name,
            "n_public_tests": len(pub_cases),
            "n_private_tests": len(priv_cases),
            "n_total_tests": len(combined_cases),
            "tests_path": str(t_path.relative_to(PROJECT_ROOT)),
        }
        rec["instruct_prompt"] = build_lcb_instruct_prompt(rec)
        meta_records.append(rec)

    write_jsonl(LCB_META_PATH, meta_records)
    print(
        f"[14_lcb] Prepared {len(meta_records)} Medium+Hard LiveCodeBench tasks -> {LCB_META_PATH}\n"
        f"  Date window : {meta_records[0]['contest_date']} to {meta_records[-1]['contest_date']}\n"
        f"  Difficulty  : {dict(Counter(m['difficulty'] for m in meta_records))}\n"
        f"  Platform    : {dict(Counter(m['platform'] for m in meta_records))}\n"
        f"  Avg tests   : {np.mean([m['n_total_tests'] for m in meta_records]):.1f} | bad_json={bad_json}"
    )


def load_lcb_tasks() -> list[dict[str, Any]]:
    if not LCB_META_PATH.exists():
        raise FileNotFoundError(f"Missing {LCB_META_PATH}. Run `--mode prepare-data` first.")
    return load_jsonl(LCB_META_PATH)


def _get_tests_path(task: dict[str, Any]) -> Path:
    return PROJECT_ROOT / str(task["tests_path"])


def _extract_lcb_code(raw_response: str, task: dict[str, Any]) -> str:
    ep = task.get("entry_point") or None
    return extract_python_code(raw_response, entry_point=ep)


# ==============================================================================
# Mode 2: Generate & Evaluate C0 (Qwen for Weak-Start, DeepSeek for Full-Strong)
# ==============================================================================


def run_prepare_c0(args: argparse.Namespace) -> None:
    c0_model = args.c0_model
    out_dir = LCB_WEAK_DIR if c0_model == "qwen" else LCB_STRONG_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / f"raw_c0_{c0_model}.jsonl"
    ev_path = out_dir / f"eval_c0_{c0_model}.jsonl"

    tasks = load_lcb_tasks()
    target_tasks = tasks[: args.limit] if args.limit else tasks
    task_map = {t["task_id"]: t for t in target_tasks}

    cfg = load_model_config(c0_model, thinking="disabled")
    done_gen = load_completed_task_ids(raw_path)
    pending_gen = [t for t in target_tasks if t["task_id"] not in done_gen]
    print(
        f"[14_lcb] C0 Gen ({c0_model} / {cfg.model_name}): target={len(target_tasks)}, "
        f"done={len(target_tasks) - len(pending_gen)}, pending={len(pending_gen)}"
    )

    write_lock = threading.Lock()
    if pending_gen:
        def _gen_one(task: dict[str, Any]) -> dict[str, Any]:
            tid = task["task_id"]
            messages = build_lcb_c0_messages(task)
            client = create_openai_client(cfg, timeout=args.timeout)
            res = call_chat_completion(
                client=client,
                model_name=cfg.model_name,
                messages=messages,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                thinking=cfg.thinking,
            )
            code = _extract_lcb_code(res.raw_response, task)
            return {
                "task_id": tid,
                "model_alias": c0_model,
                "model_name": cfg.model_name,
                "entry_point": task.get("entry_point", ""),
                "difficulty": task["difficulty"],
                "platform": task["platform"],
                "temperature": args.temperature,
                "raw_response": res.raw_response,
                "reasoning_content": res.reasoning_content,
                "extracted_code": code,
                "prompt_tokens": int(res.prompt_tokens),
                "completion_tokens": int(res.completion_tokens),
                "total_tokens": int(res.total_tokens),
                "latency_sec": float(res.latency_sec),
                "finish_reason": res.finish_reason,
                "timestamp": datetime.now(UTC).isoformat(),
            }

        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_gen_one, t): t["task_id"] for t in pending_gen}
            for fut in tqdm(as_completed(futs), total=len(futs), desc=f"LCB {c0_model} C0 Gen"):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(raw_path, rec)

    # Local evaluation in isolated subprocess sandbox
    raw_map = {str(r["task_id"]): r for r in load_jsonl(raw_path) if r.get("task_id")}
    done_ev = {str(r["task_id"]) for r in load_jsonl(ev_path) if r.get("task_id") and "r0_pass" in r}
    pending_ev = [t["task_id"] for t in target_tasks if t["task_id"] in raw_map and t["task_id"] not in done_ev]
    print(
        f"[14_lcb] C0 Eval ({c0_model}): target={len(target_tasks)}, "
        f"done={len(target_tasks) - len(pending_ev)}, pending={len(pending_ev)}"
    )

    if pending_ev:
        def _eval_one(tid: str) -> dict[str, Any]:
            t = task_map[tid]
            res = evaluate_lcb_solution(
                raw_map[tid].get("extracted_code", ""),
                _get_tests_path(t),
                timeout=args.eval_timeout,
            )
            nf = int(res.get("num_failures", 0))
            ne = int(res.get("num_errors", 0))
            tr = int(res.get("tests_run", 0))
            return {
                "task_id": tid,
                "model_alias": c0_model,
                "difficulty": t["difficulty"],
                "platform": t["platform"],
                "r0_pass": int(res["passed"]),
                "r0_status": res["status"],
                "r0_tests_run": tr,
                "r0_num_failures": nf,
                "r0_num_errors": ne,
                "r0_failed_tests_count": nf + ne,
                "r0_fail_ratio": round((nf + ne) / max(1, tr), 4) if tr > 0 else (0.0 if res["passed"] else 1.0),
                "r0_error": res.get("error", ""),
                "r0_eval_sec": float(res.get("eval_sec", 0.0)),
                "timestamp": datetime.now(UTC).isoformat(),
            }

        with ThreadPoolExecutor(max_workers=max(1, args.eval_workers)) as ex:
            futs = {ex.submit(_eval_one, tid): tid for tid in pending_ev}
            for fut in tqdm(as_completed(futs), total=len(futs), desc=f"LCB {c0_model} C0 Eval"):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(ev_path, rec)

    all_ev = {str(r["task_id"]): r for r in load_jsonl(ev_path) if r.get("task_id")}
    evald = [all_ev[t["task_id"]] for t in target_tasks if t["task_id"] in all_ev]
    n_p = sum(int(r["r0_pass"]) for r in evald)
    med = [r for r in evald if r["difficulty"] == "medium"]
    hrd = [r for r in evald if r["difficulty"] == "hard"]
    cats = Counter(
        compute_lcb_ci_diagnostics(
            0, r["r0_status"], r.get("r0_error", ""), r["r0_tests_run"], r["r0_num_failures"], r["r0_num_errors"]
        )["error_category"]
        for r in evald
        if int(r["r0_pass"]) == 0
    )
    print(
        f"[14_lcb] {c0_model.upper()} C0 Summary (n={len(evald)}): "
        f"Overall Pass@1={n_p}/{len(evald)} ({100.0 * n_p / max(1, len(evald)):.2f}%) | "
        f"Medium={sum(r['r0_pass'] for r in med)}/{len(med)} ({100.0 * sum(r['r0_pass'] for r in med) / max(1, len(med)):.1f}%) | "
        f"Hard={sum(r['r0_pass'] for r in hrd)}/{len(hrd)} ({100.0 * sum(r['r0_pass'] for r in hrd) / max(1, len(hrd)):.1f}%)\n"
        f"  Failing C0 error categories: {dict(cats)}"
    )


# ==============================================================================
# Mode 3: Collect Multi-Round Trajectories (T_max=4 with Early Exit)
# ==============================================================================


def run_collect(args: argparse.Namespace) -> None:
    track = args.track
    if track == "weak_start":
        out_dir = LCB_WEAK_DIR
        c0_alias = "qwen"
        split_tag = "qwen_c0_lcb200"
    elif track == "full_strong":
        out_dir = LCB_STRONG_DIR
        c0_alias = "deepseek"
        split_tag = "deepseek_c0_lcb200"
    else:
        raise ValueError(f"Unsupported track: {track}")

    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / f"raw_c0_{c0_alias}.jsonl"
    ev_path = out_dir / f"eval_c0_{c0_alias}.jsonl"

    cfg = load_model_config(args.model, thinking="disabled")
    model_tag = cfg.alias
    traj_path = out_dir / f"trajectories_{model_tag}.jsonl"

    tasks = load_lcb_tasks()
    target_tasks = tasks[: args.limit] if args.limit else tasks
    task_map = {t["task_id"]: t for t in target_tasks}

    raw_map = {str(r["task_id"]): r for r in load_jsonl(raw_path) if r.get("task_id")}
    ev_map = {str(r["task_id"]): r for r in load_jsonl(ev_path) if r.get("task_id")}

    existing = load_trajectory_index(traj_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(traj_path, rec)
            existing[key] = rec

    all_ids = [t["task_id"] for t in target_tasks if t["task_id"] in raw_map and t["task_id"] in ev_map]
    for tid in all_ids:
        if (tid, 0) not in existing:
            r0 = build_lcb_r0_record(split_tag, model_tag, tid, raw_map[tid], ev_map[tid], c0_alias)
            _persist(r0)

    max_rounds = int(args.max_rounds)

    def _task_complete(tid: str) -> bool:
        for r in range(max_rounds + 1):
            rec = existing.get((tid, r))
            if rec is None:
                return False
            if int(rec["passed"]) == 1:
                return True
        return True

    failed_ids = [tid for tid in all_ids if int(ev_map[tid]["r0_pass"]) == 0]
    pending = [tid for tid in failed_ids if not _task_complete(tid)]
    print(
        f"[14_lcb] Collect ({track}, repair={model_tag}/{cfg.model_name}): "
        f"total={len(all_ids)}, failed_C0={len(failed_ids)}, pending={len(pending)}, max_rounds={max_rounds}"
    )

    def _run_task(tid: str) -> None:
        task = task_map[tid]
        tpath = _get_tests_path(task)
        client = create_openai_client(cfg, timeout=args.timeout)
        history = [existing[(tid, 0)]]
        if int(history[0]["passed"]) == 1:
            return

        for r_idx in range(1, max_rounds + 1):
            prev_done = existing.get((tid, r_idx))
            if prev_done is not None:
                history.append(prev_done)
                if int(prev_done["passed"]) == 1:
                    return
                continue

            messages, base_rec, reverted = build_lcb_repair_messages(
                instruct_prompt=task["instruct_prompt"],
                history=history,
                next_round_idx=r_idx,
                max_trace_chars=1000,
            )
            res = call_chat_completion(
                client=client,
                model_name=cfg.model_name,
                messages=messages,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                thinking=cfg.thinking,
            )
            code = _extract_lcb_code(res.raw_response, task)
            ev = evaluate_lcb_solution(code, tpath, timeout=args.eval_timeout)
            passed = int(ev["passed"])
            diag = compute_lcb_ci_diagnostics(
                passed=passed,
                status=str(ev["status"]),
                raw_error=str(ev.get("error", "")),
                tests_run=int(ev.get("tests_run", 0)),
                num_failures=int(ev.get("num_failures", 0)),
                num_errors=int(ev.get("num_errors", 0)),
            )
            prog = compute_progress_features(
                prev_rec=history[-1],
                curr_diag=diag,
                curr_passed=passed,
                curr_code=code,
                source_code=str(base_rec.get("extracted_code", "")),
            )
            rec = {
                "task_id": tid,
                "split": split_tag,
                "model_tag": model_tag,
                "round_idx": r_idx,
                "round_model_alias": cfg.alias,
                "round_model_name": cfg.model_name,
                "round_thinking": cfg.thinking or "disabled",
                "is_bootstrapped": False,
                "reverted_to_best": bool(reverted),
                "source_round_idx": int(base_rec["round_idx"]),
                "passed": passed,
                "status": str(ev["status"]),
                "early_exit": bool(passed == 1),
                "prompt_tokens": int(res.prompt_tokens),
                "completion_tokens": int(res.completion_tokens),
                "reasoning_tokens": int(res.reasoning_tokens),
                "total_tokens": int(res.total_tokens),
                "cost_usd": float(compute_usd_cost(cfg.alias, res.prompt_tokens, res.completion_tokens)),
                "latency_sec": float(res.latency_sec),
                "eval_sec": float(ev.get("eval_sec", 0.0)),
                "finish_reason": res.finish_reason,
                "extracted_code": code,
                "raw_error": str(ev.get("error", "")),
                **diag,
                **prog,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            _persist(rec)
            history.append(rec)
            if passed == 1:
                return

    if pending:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_run_task, tid): tid for tid in pending}
            for fut in tqdm(as_completed(futs), total=len(futs), desc=f"LCB {track} {model_tag} T={max_rounds}"):
                fut.result()

    S11._print_trajectory_summary(split_tag, model_tag, all_ids, existing, max_rounds)


# ==============================================================================
# Mode 4: Export Stage-12/13-Compatible Dataset & Step Tables
# ==============================================================================


def run_export(args: argparse.Namespace) -> None:
    tasks = load_lcb_tasks()
    if args.limit:
        tasks = tasks[: args.limit]
    task_map = {t["task_id"]: t for t in tasks}
    ordered_ids = [t["task_id"] for t in tasks]
    max_rounds = int(args.max_rounds)

    # 1. Weak-Start export (Qwen C0 -> Qwen T=4 & DeepSeek T=4)
    q_idx = load_trajectory_index(LCB_WEAK_DIR / "trajectories_qwen.jsonl")
    d_idx = load_trajectory_index(LCB_WEAK_DIR / "trajectories_deepseek.jsonl")

    task_rows: list[dict[str, Any]] = []
    step_rows: list[dict[str, Any]] = []

    for tid in ordered_ids:
        if (tid, 0) not in q_idx or (tid, 0) not in d_idx:
            continue
        r0 = q_idx[(tid, 0)]
        r0_pass = int(r0["passed"])
        meta = task_map[tid]

        row: dict[str, Any] = {
            "task_id": tid,
            "split": "qwen_c0_lcb200",
            "difficulty": meta["difficulty"],
            "platform": meta["platform"],
            "contest_date": meta["contest_date"],
            "r0_pass": r0_pass,
            "needs_repair": int(r0_pass == 0),
            "r0_status": r0["status"],
            "r0_tests_run": int(r0["tests_run"]),
            "r0_failed_tests_count": int(r0["failed_tests_count"]),
            "r0_fail_ratio": float(r0["fail_ratio"]),
            "r0_error_category": r0["error_category"],
            "r0_exception_type": r0["exception_type"],
            "r0_error_is_assertion": int(r0["error_is_assertion"]),
            "r0_error_is_runtime": int(r0["error_is_runtime"]),
            "r0_error_is_timeout_or_import": int(r0["error_is_timeout_or_import"]),
            "r0_raw_error_len": int(r0["raw_error_len"]),
            "r0_traceback_depth": int(r0["traceback_depth"]),
            "r0_has_task_func_frame": int(r0["has_task_func_frame"]),
            "t0_prompt_tokens": int(r0["prompt_tokens"]),
            "t0_completion_tokens": int(r0["completion_tokens"]),
            "t0_total_tokens": int(r0["total_tokens"]),
            "t0_cost_usd": float(r0["cost_usd"]),
            "t0_latency_sec": float(r0["latency_sec"]),
            "r0_eval_sec": float(r0["eval_sec"]),
        }
        for scol in STATIC_FEATURE_COLS:
            row[scol] = 0.0

        for m, idx in (("qwen", q_idx), ("deepseek", d_idx)):
            cum_pass = r0_pass
            pass_round = 0 if r0_pass == 1 else -1
            rounds_used = tot_tok = 0
            tot_usd = tot_lat = tot_ev = 0.0
            for r in range(1, max_rounds + 1):
                rec = idx.get((tid, r))
                if rec is not None and r0_pass == 0:
                    r_pass = int(rec["passed"])
                    if r_pass == 1 and cum_pass == 0:
                        pass_round = r
                    cum_pass = max(cum_pass, r_pass)
                    rounds_used += 1
                    tot_tok += int(rec["total_tokens"])
                    tot_usd += float(rec["cost_usd"])
                    tot_lat += float(rec["latency_sec"])
                    tot_ev += float(rec["eval_sec"])
                    row[f"{m}_r{r}_cum_pass"] = cum_pass
                    row[f"{m}_r{r}_cost_usd"] = float(rec["cost_usd"])
                else:
                    row[f"{m}_r{r}_cum_pass"] = cum_pass
                    row[f"{m}_r{r}_cost_usd"] = 0.0
            row[f"{m}_final_pass"] = cum_pass
            row[f"{m}_repaired"] = int(r0_pass == 0 and cum_pass == 1)
            row[f"{m}_pass_round"] = pass_round
            row[f"{m}_rounds_used"] = rounds_used
            row[f"{m}_total_repair_tokens"] = tot_tok
            row[f"{m}_total_repair_cost_usd"] = tot_usd
            row[f"{m}_total_repair_latency_sec"] = tot_lat
            row[f"{m}_total_repair_eval_sec"] = tot_ev

        q_rep = int(row["qwen_repaired"])
        d_rep = int(row["deepseek_repaired"])
        row["y_small_pass_t4"] = q_rep
        row["y_large_pass_t4"] = d_rep
        row["y_regret_t4"] = int(r0_pass == 0 and q_rep == 0 and d_rep == 1)
        row["is_dual_fail_t4"] = int(r0_pass == 0 and q_rep == 0 and d_rep == 0)
        row["is_both_pass_t4"] = int(r0_pass == 0 and q_rep == 1 and d_rep == 1)
        row["is_qwen_only_t4"] = int(r0_pass == 0 and q_rep == 1 and d_rep == 0)
        task_rows.append(row)

        if r0_pass == 0:
            for r in range(1, max_rounds + 1):
                prev_q = q_idx.get((tid, r - 1))
                curr_q = q_idx.get((tid, r))
                if prev_q is None or curr_q is None or int(prev_q["passed"]) == 1:
                    break
                q_pass_rem = int(
                    any(
                        int(q_idx[(tid, k)]["passed"]) == 1
                        for k in range(r, max_rounds + 1)
                        if (tid, k) in q_idx
                    )
                )
                d_pass_rem = int(row["deepseek_repaired"])
                step_rows.append(
                    {
                        "task_id": tid,
                        "split": "qwen_c0_lcb200",
                        "difficulty": meta["difficulty"],
                        "platform": meta["platform"],
                        "round_idx": r,
                        "error_category": prev_q["error_category"],
                        "exception_type": prev_q["exception_type"],
                        "error_is_assertion": int(prev_q["error_is_assertion"]),
                        "error_is_runtime": int(prev_q["error_is_runtime"]),
                        "error_is_timeout_or_import": int(prev_q["error_is_timeout_or_import"]),
                        "failed_tests_count": int(prev_q["failed_tests_count"]),
                        "tests_run": int(prev_q["tests_run"]),
                        "fail_ratio": float(prev_q["fail_ratio"]),
                        "raw_error_len": int(prev_q["raw_error_len"]),
                        "traceback_depth": int(prev_q["traceback_depth"]),
                        "has_task_func_frame": int(prev_q["has_task_func_frame"]),
                        "prev_failed_tests_count": int(prev_q["prev_failed_tests_count"]),
                        "delta_failed_tests": int(prev_q["delta_failed_tests"]),
                        "progress_state": prev_q["progress_state"],
                        "stagnation_rounds": int(prev_q["stagnation_rounds"]),
                        "error_transition": prev_q["error_transition"],
                        "code_changed": int(prev_q["code_changed"]),
                        **{scol: 0.0 for scol in STATIC_FEATURE_COLS},
                        "qwen_pass_r": int(curr_q["passed"]),
                        "qwen_pass_remaining": q_pass_rem,
                        "deepseek_pass_remaining": d_pass_rem,
                        "y_small_pass_step": q_pass_rem,
                        "y_regret_step": int(q_pass_rem == 0 and d_pass_rem == 1),
                        "y_dual_fail_step": int(q_pass_rem == 0 and d_pass_rem == 0),
                    }
                )

    ds_df = pd.DataFrame(task_rows)
    st_df = pd.DataFrame(step_rows)
    ds_df.to_csv(LCB_WEAK_DIR / "dataset_qwen_c0_lcb200.csv", index=False, encoding="utf-8-sig")
    st_df.to_csv(LCB_WEAK_DIR / "steps_qwen_c0_lcb200.csv", index=False, encoding="utf-8-sig")

    # 2. Full-Strong export (DeepSeek C0 + DeepSeek T=4)
    fs_idx = load_trajectory_index(LCB_STRONG_DIR / "trajectories_deepseek.jsonl")
    fs_rows: list[dict[str, Any]] = []
    for tid in ordered_ids:
        if (tid, 0) not in fs_idx:
            continue
        r0 = fs_idx[(tid, 0)]
        r0_pass = int(r0["passed"])
        meta = task_map[tid]
        cum_pass = r0_pass
        tot_usd = 0.0
        for r in range(1, max_rounds + 1):
            rec = fs_idx.get((tid, r))
            if rec is not None and r0_pass == 0:
                cum_pass = max(cum_pass, int(rec["passed"]))
                tot_usd += float(rec["cost_usd"])
        fs_rows.append(
            {
                "task_id": tid,
                "difficulty": meta["difficulty"],
                "platform": meta["platform"],
                "r0_pass": r0_pass,
                "deepseek_final_pass": cum_pass,
                "is_dual_fail_t4": int(r0_pass == 0 and cum_pass == 0),
                "t0_cost_usd": float(r0["cost_usd"]),
                "deepseek_total_repair_cost_usd": tot_usd,
            }
        )
    fs_df = pd.DataFrame(fs_rows)
    fs_df.to_csv(LCB_STRONG_DIR / "dataset_full_strong_lcb200.csv", index=False, encoding="utf-8-sig")

    n = len(ds_df)
    nf = len(fs_df)
    print(
        f"[14_lcb] Exported LiveCodeBench-200: Weak-Start n={n}, steps={len(st_df)} | Full-Strong n={nf}\n"
        f"  Weak-Start Pass@1: Qwen-C0={int(ds_df['r0_pass'].sum())}/{n} ({100*ds_df['r0_pass'].mean():.2f}%) | "
        f"Full-Weak(T=4)={int(ds_df['qwen_final_pass'].sum())}/{n} ({100*ds_df['qwen_final_pass'].mean():.2f}%) | "
        f"Weak-C0+Always-DS={int(ds_df['deepseek_final_pass'].sum())}/{n} ({100*ds_df['deepseek_final_pass'].mean():.2f}%)\n"
        f"  Weak-Start Breakdown: Regret={int(ds_df['y_regret_t4'].sum())}, Dual-Fail={int(ds_df['is_dual_fail_t4'].sum())}, "
        f"Both={int(ds_df['is_both_pass_t4'].sum())}, Qwen-Only={int(ds_df['is_qwen_only_t4'].sum())}"
    )
    if nf > 0:
        print(
            f"  Full-Strong Pass@1: DS-C0={int(fs_df['r0_pass'].sum())}/{nf} ({100*fs_df['r0_pass'].mean():.2f}%) | "
            f"Full-Strong(T=4)={int(fs_df['deepseek_final_pass'].sum())}/{nf} ({100*fs_df['deepseek_final_pass'].mean():.2f}%)"
        )


# ==============================================================================
# Mode 5: Full Cross-Domain Routing, Drift-Adaptation & Publication Analysis
# ==============================================================================


def _load_lcb_weak_data() -> dict[str, Any]:
    ds_df = pd.read_csv(LCB_WEAK_DIR / "dataset_qwen_c0_lcb200.csv")
    st_df = pd.read_csv(LCB_WEAK_DIR / "steps_qwen_c0_lcb200.csv")

    def _idx(p: Path) -> dict[str, dict[int, dict[str, Any]]]:
        out: dict[str, dict[int, dict[str, Any]]] = {}
        for r in load_jsonl(p):
            out.setdefault(str(r["task_id"]), {})[int(r["round_idx"])] = r
        return out

    return {
        "split": "lcb200",
        "ds_df": ds_df,
        "st_df": st_df,
        "q_traj": _idx(LCB_WEAK_DIR / "trajectories_qwen.jsonl"),
        "d_traj": _idx(LCB_WEAK_DIR / "trajectories_deepseek.jsonl"),
    }


def _eval_lcb_full_strong(large_price_mult: float = 1.0) -> tuple[dict[str, Any], dict[str, Any]]:
    fs_df = pd.read_csv(LCB_STRONG_DIR / "dataset_full_strong_lcb200.csv")
    d_traj: dict[str, dict[int, dict[str, Any]]] = {}
    for r in load_jsonl(LCB_STRONG_DIR / "trajectories_deepseek.jsonl"):
        d_traj.setdefault(str(r["task_id"]), {})[int(r["round_idx"])] = r
    n = len(fs_df)

    def _run(run_repair: bool) -> dict[str, Any]:
        pass_vec = np.zeros(n, dtype=int)
        pass_by_r = np.zeros((5, n), dtype=int)
        tot_tok = np.zeros(n, dtype=float)
        rep_tok = np.zeros(n, dtype=float)
        tot_usd = np.zeros(n, dtype=float)
        rep_usd = np.zeros(n, dtype=float)
        tot_lat = np.zeros(n, dtype=float)
        d_calls = 0
        d_df_calls = 0
        for idx, row in fs_df.iterrows():
            tid = str(row["task_id"])
            r0 = d_traj[tid][0]
            tot_tok[idx] += float(r0["total_tokens"])
            tot_usd[idx] += _reprice_cost(r0, "deepseek", large_price_mult)
            tot_lat[idx] += float(r0["latency_sec"]) + float(r0["eval_sec"])
            if int(r0["passed"]) == 1:
                pass_vec[idx] = 1
                pass_by_r[:, idx] = 1
                continue
            if not run_repair:
                continue
            for r in range(1, 5):
                rec = d_traj[tid].get(r)
                if rec is None:
                    break
                d_calls += 1
                if int(row["is_dual_fail_t4"]) == 1:
                    d_df_calls += 1
                tok = float(rec["total_tokens"])
                usd = _reprice_cost(rec, "deepseek", large_price_mult)
                lat = float(rec["latency_sec"]) + float(rec["eval_sec"])
                rep_tok[idx] += tok
                tot_tok[idx] += tok
                rep_usd[idx] += usd
                tot_usd[idx] += usd
                tot_lat[idx] += lat
                if int(rec["passed"]) == 1:
                    pass_vec[idx] = 1
                    pass_by_r[r:, idx] = 1
                    break

        p1 = 100.0 * float(pass_vec.mean())
        t_usd_1k = 1000.0 * float(tot_usd.mean())
        r_usd_1k = 1000.0 * float(rep_usd.mean())
        return {
            "n_tasks": n,
            "passed_tasks": int(pass_vec.sum()),
            "pass_at_1_pct": p1,
            "pass_vec": pass_vec,
            "pass_by_round_pct": [100.0 * float(pass_by_r[r].mean()) for r in range(5)],
            "avg_tokens_per_task": float(tot_tok.mean()),
            "total_usd_per_1k": t_usd_1k,
            "repair_usd_per_1k": r_usd_1k,
            "efficiency_score": p1 / max(1e-9, t_usd_1k),
            "avg_latency_sec": float(tot_lat.mean()),
            "dual_fail_waste_rate_pct": 100.0 * d_df_calls / max(1, d_calls),
            "dual_fail_interception_rate_pct": 0.0 if run_repair else 100.0,
            "qwen_calls": 0,
            "deepseek_calls": n + d_calls,
            "early_stop_tasks": 0,
            "large_route_pct": 100.0 if run_repair else 0.0,
        }

    return _run(False), _run(True)


def _make_scale_invariant_split(split_data: dict[str, Any]) -> dict[str, Any]:
    """Per-task scale-invariant normalization removing benchmark test-suite size shift.

    Replaces raw suite-size counts (`tests_run`, `failed_tests_count`, `prev_failed_tests_count`,
    `delta_failed_tests`) with per-task unit-normalized ratios scaled to a canonical 5-test basis.
    Uses ONLY each task's own `tests_run` (zero target-domain peeking).
    """
    st = split_data["st_df"].copy()
    tr = np.maximum(st["tests_run"].astype(float).values, 1.0)
    st["failed_tests_count"] = np.clip(st["fail_ratio"].astype(float).values, 0.0, 1.0) * 5.0
    st["prev_failed_tests_count"] = np.clip(st["prev_failed_tests_count"].astype(float).values / tr, 0.0, 1.0) * 5.0
    st["delta_failed_tests"] = np.clip(st["delta_failed_tests"].astype(float).values / tr, -1.0, 1.0) * 5.0
    st["tests_run"] = 5.0
    return {**split_data, "st_df": st}


def run_analyze(args: argparse.Namespace) -> None:
    LCB_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Source prior: BigCodeBench-Hard Weak-Start (strictly read-only!)
    bcb_hard_w = S13._load_weak_split_data("hard148")
    lcb_w = _load_lcb_weak_data()
    ev_sc0, ev_fs = _eval_lcb_full_strong(large_price_mult=1.0)

    # 1. Static boundaries & Zero-Shot Rule on LiveCodeBench-200
    ev_wc0 = simulate_multiround_policy(lcb_w, None, mode="c0_only")
    ev_fw = simulate_multiround_policy(lcb_w, None, mode="always_qwen")
    ev_w_ds = simulate_multiround_policy(lcb_w, None, mode="always_deepseek")
    ev_rule = simulate_multiround_policy(lcb_w, None, mode="zeroshot_rule")

    # Per-round pass curves
    pr_rows = []
    for r in range(5):
        pr_rows.append(
            {
                "split": "lcb200",
                "round_idx": r,
                "full_weak_pass_pct": round(ev_fw["pass_by_round_pct"][r], 2),
                "weak_c0_always_ds_pass_pct": round(ev_w_ds["pass_by_round_pct"][r], 2),
                "full_strong_pass_pct": round(ev_fs["pass_by_round_pct"][r], 2),
                "gap_weak_ds_minus_full_weak_pp": round(ev_w_ds["pass_by_round_pct"][r] - ev_fw["pass_by_round_pct"][r], 2),
                "gap_full_strong_minus_full_weak_pp": round(ev_fs["pass_by_round_pct"][r] - ev_fw["pass_by_round_pct"][r], 2),
            }
        )
    pr_df = pd.DataFrame(pr_rows)
    pr_df.to_csv(LCB_RESULTS_DIR / "lcb200_per_round_curves.csv", index=False, encoding="utf-8-sig")

    # 2. Error taxonomy distribution shift: BigCodeBench-Hard vs LiveCodeBench-200
    bcb_fail = bcb_hard_w["ds_df"][bcb_hard_w["ds_df"]["needs_repair"] == 1]
    lcb_fail = lcb_w["ds_df"][lcb_w["ds_df"]["needs_repair"] == 1]
    all_cats = sorted(set(bcb_fail["r0_error_category"].unique()) | set(lcb_fail["r0_error_category"].unique()))
    shift_rows = []
    for cat in all_cats:
        b_cnt = int((bcb_fail["r0_error_category"] == cat).sum())
        l_cnt = int((lcb_fail["r0_error_category"] == cat).sum())
        shift_rows.append(
            {
                "error_category": cat,
                "bcb_hard_count": b_cnt,
                "bcb_hard_pct": round(100.0 * b_cnt / max(1, len(bcb_fail)), 2),
                "lcb200_count": l_cnt,
                "lcb200_pct": round(100.0 * l_cnt / max(1, len(lcb_fail)), 2),
                "shift_pp": round(100.0 * l_cnt / max(1, len(lcb_fail)) - 100.0 * b_cnt / max(1, len(bcb_fail)), 2),
            }
        )
    shift_df = pd.DataFrame(shift_rows).sort_values("lcb200_pct", ascending=False)
    shift_df.to_csv(LCB_RESULTS_DIR / "lcb200_error_taxonomy_shift.csv", index=False, encoding="utf-8-sig")

    # 3. Stratified breakdown by Difficulty (Medium vs Hard) and Platform (LeetCode vs AtCoder)
    fs_df = pd.read_csv(LCB_STRONG_DIR / "dataset_full_strong_lcb200.csv")
    merged_sub = lcb_w["ds_df"].merge(
        fs_df[["task_id", "r0_pass", "deepseek_final_pass"]].rename(
            columns={"r0_pass": "fs_r0_pass", "deepseek_final_pass": "fs_final_pass"}
        ),
        on="task_id",
        how="left",
    )
    sub_rows = []
    for dim, val in [
        ("difficulty", "medium"),
        ("difficulty", "hard"),
        ("platform", "leetcode"),
        ("platform", "atcoder"),
    ]:
        s = merged_sub[merged_sub[dim] == val]
        n_s = len(s)
        sub_rows.append(
            {
                "slice_type": dim,
                "slice_value": val,
                "n_tasks": n_s,
                "qwen_c0_pass_pct": round(100.0 * s["r0_pass"].mean(), 2),
                "full_weak_t4_pass_pct": round(100.0 * s["qwen_final_pass"].mean(), 2),
                "weak_c0_ds_t4_pass_pct": round(100.0 * s["deepseek_final_pass"].mean(), 2),
                "ds_c0_pass_pct": round(100.0 * s["fs_r0_pass"].mean(), 2),
                "full_strong_t4_pass_pct": round(100.0 * s["fs_final_pass"].mean(), 2),
                "regret_tasks": int(s["y_regret_t4"].sum()),
                "dual_fail_tasks": int(s["is_dual_fail_t4"].sum()),
                "both_pass_tasks": int(s["is_both_pass_t4"].sum()),
                "qwen_only_tasks": int(s["is_qwen_only_t4"].sum()),
            }
        )
    sub_df = pd.DataFrame(sub_rows)
    sub_df.to_csv(LCB_RESULTS_DIR / "lcb200_difficulty_platform_breakdown.csv", index=False, encoding="utf-8-sig")

    # 4. Calibrate V_fix strictly on BigCodeBench-Hard (zero peeking on LiveCodeBench-200!)
    ev_bh_fw = simulate_multiround_policy(bcb_hard_w, None, mode="always_qwen")
    ev_bh_ds = simulate_multiround_policy(bcb_hard_w, None, mode="always_deepseek")
    delta_fixes_h = max(1, ev_bh_ds["passed_tasks"] - ev_bh_fw["passed_tasks"])
    delta_usd_h = ((ev_bh_ds["repair_usd_per_1k"] - ev_bh_fw["repair_usd_per_1k"]) / 1000.0) * ev_bh_fw["n_tasks"]
    v_fix_bcb = round(2.0 * (delta_usd_h / delta_fixes_h), 4)
    print(f"[14_lcb] Source BigCodeBench-Hard calibrated V_fix = ${v_fix_bcb:.4f}/fix (zero LCB peeking)")

    # Cross-Domain Frozen Transfer (Trained on BigCodeBench-Hard -> Zero-Shot on LiveCodeBench-200)
    reg_pure_lr = evaluate_router_hard_and_holdout(
        bcb_hard_w, lcb_w, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="pure_routing", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    reg_pure_dt2 = evaluate_router_hard_and_holdout(
        bcb_hard_w, lcb_w, target_mode="regret", feature_set="ci_progress", arch="dt2", policy_mode="pure_routing", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    reg_pure_rf2 = evaluate_router_hard_and_holdout(
        bcb_hard_w, lcb_w, target_mode="regret", feature_set="ci_progress", arch="rf2", policy_mode="pure_routing", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    reg_casc_lr = evaluate_router_hard_and_holdout(
        bcb_hard_w, lcb_w, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    reg_casc_dt2 = evaluate_router_hard_and_holdout(
        bcb_hard_w, lcb_w, target_mode="regret", feature_set="ci_progress", arch="dt2", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    leg_casc_lr = evaluate_router_hard_and_holdout(
        bcb_hard_w, lcb_w, target_mode="legacy_small_pass", feature_set="ci_progress", arch="lr", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    leg_pure_lr = evaluate_router_hard_and_holdout(
        bcb_hard_w, lcb_w, target_mode="legacy_small_pass", feature_set="ci_progress", arch="lr", policy_mode="pure_routing", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )

    # Online Drift-Adaptive Streaming (Warm-started on BigCodeBench-Hard -> Chronological stream over LCB-200!)
    online_hat = run_online_drift_streaming(
        bcb_hard_w, lcb_w, init_tau_e=reg_casc_dt2["frozen_tau_e"], init_tau_s=reg_casc_dt2["frozen_tau_s"], method="hat", policy_mode="gated_cascade"
    )
    online_roll = run_online_drift_streaming(
        bcb_hard_w, lcb_w, init_tau_e=reg_casc_lr["frozen_tau_e"], init_tau_s=reg_casc_lr["frozen_tau_s"], method="rolling_calib", policy_mode="gated_cascade"
    )

    # Scale-Invariant Cross-Domain Transfer & Streaming (removing 5-test vs 40-test covariate scale shift!)
    bcb_si = _make_scale_invariant_split(bcb_hard_w)
    lcb_si = _make_scale_invariant_split(lcb_w)
    si_pure_lr = evaluate_router_hard_and_holdout(
        bcb_si, lcb_si, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="pure_routing", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    si_casc_lr = evaluate_router_hard_and_holdout(
        bcb_si, lcb_si, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    si_casc_dt2 = evaluate_router_hard_and_holdout(
        bcb_si, lcb_si, target_mode="regret", feature_set="ci_progress", arch="dt2", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_bcb, seed=args.seed
    )
    si_online_hat = run_online_drift_streaming(
        bcb_si, lcb_si, init_tau_e=si_casc_dt2["frozen_tau_e"], init_tau_s=si_casc_dt2["frozen_tau_s"], method="hat", policy_mode="gated_cascade"
    )
    si_online_roll = run_online_drift_streaming(
        bcb_si, lcb_si, init_tau_e=si_casc_lr["frozen_tau_e"], init_tau_s=si_casc_lr["frozen_tau_s"], method="rolling_calib", policy_mode="gated_cascade"
    )

    # In-Domain 5-Fold Nested-CV Upper Bound on LiveCodeBench-200 itself
    delta_fixes_l = max(1, ev_w_ds["passed_tasks"] - ev_fw["passed_tasks"])
    delta_usd_l = ((ev_w_ds["repair_usd_per_1k"] - ev_fw["repair_usd_per_1k"]) / 1000.0) * ev_fw["n_tasks"]
    v_fix_lcb = round(2.0 * (delta_usd_l / delta_fixes_l), 4)
    in_dom_casc_lr = evaluate_router_hard_and_holdout(
        lcb_w, lcb_w, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_lcb, seed=args.seed
    )

    # 5. Build Main Summary Table
    summary_rows: list[dict[str, Any]] = []
    sname = "lcb200"

    summary_rows.append(_format_e2e_row(sname, "0. Full-Strong Control", "Strong-C0 Only (DeepSeek C0)", ev_sc0, ev_fw, ev_fs, None, c0_model="deepseek"))
    summary_rows.append(_format_e2e_row(sname, "0. Full-Strong Control", "Full-Strong (DeepSeek C0 + DeepSeek T=4)", ev_fs, ev_fw, ev_fs, None, c0_model="deepseek"))

    summary_rows.append(_format_e2e_row(sname, "1. Weak-Start Boundary", "Weak-C0 Only (Qwen C0)", ev_wc0, ev_fw, ev_fs, None))
    summary_rows.append(_format_e2e_row(sname, "1. Weak-Start Boundary", "Full-Weak (Qwen C0 + Qwen T=4)", ev_fw, ev_fw, ev_fs, None))
    summary_rows.append(_format_e2e_row(sname, "1. Weak-Start Boundary", "Weak-C0 + Always-Strong Repair (Qwen C0 + DS T=4)", ev_w_ds, ev_fw, ev_fs, None))

    ref_casc = reg_casc_lr["hold_ev"]
    r_ctrl = matched_ratio_random_eval(lcb_w, ref_casc, mode="gated_cascade", n_runs=args.mc_runs, seed=2026)
    rand_synth = {
        **ref_casc,
        "passed_tasks": round(r_ctrl["rand_pass_mean_pct"] * ref_casc["n_tasks"] / 100.0, 1),
        "pass_at_1_pct": r_ctrl["rand_pass_mean_pct"],
        "repair_usd_per_1k": r_ctrl["rand_repair_usd_1k"],
        "total_usd_per_1k": ev_wc0["total_usd_per_1k"] + r_ctrl["rand_repair_usd_1k"],
    }
    summary_rows.append(_format_e2e_row(sname, "2. Statistical Control", f"Weak-Start Matched-Ratio Random (1000x MC, @{ref_casc['large_route_pct']:.0f}% Large)", rand_synth, ev_fw, ev_fs, {"delta_vs_random_pp": 0.0}))

    r_rule = matched_ratio_random_eval(lcb_w, ev_rule, mode="pure_routing", n_runs=args.mc_runs, seed=2027)
    summary_rows.append(_format_e2e_row(sname, "3. Zero-Shot Rule", "Weak-Start Zero-Shot CI-Progress Rule", ev_rule, ev_fw, ev_fs, r_rule))

    for lbl, robj in [
        ("Cross-Domain Frozen Regret-Router (L2-LR, BCB->LCB)", reg_pure_lr),
        ("Cross-Domain Frozen Regret-Router (Shallow DT d=2, BCB->LCB)", reg_pure_dt2),
        ("Cross-Domain Frozen Regret-Router (Shallow RF d=2, BCB->LCB)", reg_pure_rf2),
    ]:
        ev_m = robj["hold_ev"]
        r_m = matched_ratio_random_eval(lcb_w, ev_m, mode="pure_routing", n_runs=args.mc_runs, seed=2028)
        summary_rows.append(_format_e2e_row(sname, "4. Cross-Domain Frozen Router", lbl, ev_m, ev_fw, ev_fs, r_m))

    for lbl, om in [
        ("Online HAT (BCB->LCB Streaming, Raw)", online_hat),
        ("Online Rolling-Calibration (BCB->LCB Streaming, Raw)", online_roll),
        ("Online HAT (BCB->LCB Streaming, Scale-Invariant)", si_online_hat),
        ("Online Rolling-Calibration (BCB->LCB Streaming, Scale-Invariant)", si_online_roll),
    ]:
        r_o = matched_ratio_random_eval(lcb_w, om["ev"], mode="gated_cascade", n_runs=args.mc_runs, seed=2029)
        summary_rows.append(_format_e2e_row(sname, "5. Online Drift-Adaptive", lbl, om["ev"], ev_fw, ev_fs, r_o))

    summary_rows.append(_format_e2e_row(sname, "6. Regret-Gated Cascade", "Cross-Domain Frozen Cascade (Raw CI-Progress, BCB->LCB)", ref_casc, ev_fw, ev_fs, r_ctrl))
    r_si_casc = matched_ratio_random_eval(lcb_w, si_casc_lr["hold_ev"], mode="gated_cascade", n_runs=args.mc_runs, seed=2032)
    summary_rows.append(_format_e2e_row(sname, "6. Regret-Gated Cascade", "Cross-Domain Frozen Cascade (Scale-Invariant, BCB->LCB)", si_casc_lr["hold_ev"], ev_fw, ev_fs, r_si_casc))
    r_si_pure = matched_ratio_random_eval(lcb_w, si_pure_lr["hold_ev"], mode="pure_routing", n_runs=args.mc_runs, seed=2033)
    summary_rows.append(_format_e2e_row(sname, "4. Cross-Domain Frozen Router", "Cross-Domain Frozen Regret-Router (Scale-Invariant LR, BCB->LCB)", si_pure_lr["hold_ev"], ev_fw, ev_fs, r_si_pure))

    r_in = matched_ratio_random_eval(lcb_w, in_dom_casc_lr["hard_ev"], mode="gated_cascade", n_runs=args.mc_runs, seed=2031)
    summary_rows.append(_format_e2e_row(sname, "7. In-Domain Upper Bound", "In-Domain 5-Fold Nested-CV Regret-Gated Cascade (L2-LR)", in_dom_casc_lr["hard_ev"], ev_fw, ev_fs, r_in))

    sum_df = pd.DataFrame(summary_rows)
    sum_df.to_csv(LCB_RESULTS_DIR / "lcb200_weak_start_vs_full_strong_summary.csv", index=False, encoding="utf-8-sig")

    # Dedicated Scale-Invariant Covariate Shift Ablation CSV
    si_abl_rows = []
    for feat_lbl, m_lbl, ev_o, auc_v, r_mode in [
        ("Raw CI-Progress (Unnormalized Counts)", "Frozen Pure LR", reg_pure_lr["hold_ev"], reg_pure_lr["hold_regret_auc"], "pure_routing"),
        ("Scale-Invariant CI-Progress", "Frozen Pure LR", si_pure_lr["hold_ev"], si_pure_lr["hold_regret_auc"], "pure_routing"),
        ("Raw CI-Progress (Unnormalized Counts)", "Frozen Cascade LR", reg_casc_lr["hold_ev"], reg_casc_lr["hold_regret_auc"], "gated_cascade"),
        ("Scale-Invariant CI-Progress", "Frozen Cascade LR", si_casc_lr["hold_ev"], si_casc_lr["hold_regret_auc"], "gated_cascade"),
        ("Raw CI-Progress (Unnormalized Counts)", "Online Rolling-Calib", online_roll["ev"], float("nan"), "gated_cascade"),
        ("Scale-Invariant CI-Progress", "Online Rolling-Calib", si_online_roll["ev"], float("nan"), "gated_cascade"),
        ("Raw CI-Progress (Unnormalized Counts)", "Online HAT", online_hat["ev"], float("nan"), "gated_cascade"),
        ("Scale-Invariant CI-Progress", "Online HAT", si_online_hat["ev"], float("nan"), "gated_cascade"),
    ]:
        rm = matched_ratio_random_eval(lcb_w, ev_o, mode=r_mode, n_runs=args.mc_runs, seed=2034)
        si_abl_rows.append(
            _format_e2e_row(
                sname,
                m_lbl,
                f"{m_lbl} [{feat_lbl}]",
                ev_o,
                ev_fw,
                ev_fs,
                rm,
                extra={"feature_normalization": feat_lbl, "regret_auc": round(auc_v, 4) if not np.isnan(auc_v) else None},
            )
        )
    si_abl_df = pd.DataFrame(si_abl_rows)
    si_abl_df.to_csv(LCB_RESULTS_DIR / "lcb200_scale_invariant_ablation.csv", index=False, encoding="utf-8-sig")

    # 6. Table 7 vs Legacy Ablation (Cross-Domain BCB->LCB)
    abl_rows = []
    for mkey, mshort, t7_obj, leg_obj in [
        ("pure_routing", "Pure (LR)", reg_pure_lr, leg_pure_lr),
        ("gated_cascade", "Cascade (LR)", reg_casc_lr, leg_casc_lr),
    ]:
        for tlbl, obj in [("Table 7 Regret (Dual-Fail->0)", t7_obj), ("Legacy P(Small Pass)", leg_obj)]:
            ev_m = obj["hold_ev"]
            r_m = matched_ratio_random_eval(lcb_w, ev_m, mode=mkey, n_runs=args.mc_runs, seed=2030)
            abl_rows.append(
                _format_e2e_row(
                    sname,
                    mshort,
                    f"{tlbl} [{mshort}]",
                    ev_m,
                    ev_fw,
                    ev_fs,
                    r_m,
                    extra={"target_label": tlbl, "regret_auc": round(obj["hold_regret_auc"], 4)},
                )
            )
    pd.DataFrame(abl_rows).to_csv(LCB_RESULTS_DIR / "lcb200_table7_vs_legacy.csv", index=False, encoding="utf-8-sig")

    # 7. Cost-Ratio Sensitivity Sweep (3.4:1, 8:1, 20:1)
    cost_rows = []
    for r_lbl, l_mult in [
        ("3.4:1 (Current API)", 1.0),
        ("8:1 (AdaptEvolve 4B/32B)", 8.0 / 3.4),
        ("20:1 (Fast vs Reasoning)", 20.0 / 3.4),
    ]:
        _, ev_fs_c = _eval_lcb_full_strong(large_price_mult=l_mult)
        ev_fw_c = simulate_multiround_policy(lcb_w, None, mode="always_qwen", large_price_mult=l_mult)
        ev_wds_c = simulate_multiround_policy(lcb_w, None, mode="always_deepseek", large_price_mult=l_mult)
        ev_rc_c = simulate_multiround_policy(
            lcb_w,
            si_casc_lr["hold_score_map"],
            mode="gated_cascade",
            tau_escalate=si_casc_lr["frozen_tau_e"],
            tau_stop=si_casc_lr["frozen_tau_s"],
            qwen_probe_rounds=1,
            large_price_mult=l_mult,
        )
        for st_lbl, ev_o, c0_m in [
            ("Full-Strong (DS C0 + DS T=4)", ev_fs_c, "deepseek"),
            ("Full-Weak (Qwen C0 + Qwen T=4)", ev_fw_c, "qwen"),
            ("Weak-C0 + Always-Strong Repair", ev_wds_c, "qwen"),
            ("Scale-Invariant Frozen Cascade (BCB->LCB)", ev_rc_c, "qwen"),
        ]:
            cost_rows.append(_format_e2e_row(sname, r_lbl, st_lbl, ev_o, ev_fw_c, ev_fs_c, None, c0_model=c0_m, extra={"cost_ratio_regime": r_lbl}))
    pd.DataFrame(cost_rows).to_csv(LCB_RESULTS_DIR / "lcb200_cost_ratio_sensitivity.csv", index=False, encoding="utf-8-sig")

    # 8. Plots
    _plot_lcb_curves(pr_df, LCB_RESULTS_DIR / "fig_lcb_1_pass_curves.png")
    band = compute_random_pareto_band(lcb_w, n_runs=args.mc_runs, seed=2026)
    band["total_usd_1k_mean"] = ev_wc0["total_usd_per_1k"] + band["repair_usd_1k_mean"]
    _plot_lcb_pareto(sum_df, band, LCB_RESULTS_DIR / "fig_lcb_2_pareto_vs_full_strong.png")
    _plot_lcb_shift_and_slices(shift_df, sub_df, LCB_RESULTS_DIR / "fig_lcb_3_error_shift_and_breakdown.png")

    # 9. Optional Live End-to-End validation
    live_path = args.live_jsonl or (LCB_WEAK_DIR / "live_routed_weak_start_regret_gated_cascade_lr.jsonl")
    if live_path.exists():
        live_df = S13._eval_weak_live(lcb_w, live_path, ref_casc, ev_fw, ev_fs)
        live_df["split"] = "lcb200"
        live_df.to_csv(LCB_RESULTS_DIR / "lcb200_live_vs_offline.csv", index=False, encoding="utf-8-sig")
        _plot_lcb_live(live_df, LCB_RESULTS_DIR / "fig_lcb_4_live_vs_full_strong.png")
        print("\n[14_lcb] LiveCross-Domain Hybrid vs Offline vs Full-Strong:")
        print(
            live_df[
                ["strategy", "pass_at_1_pct", "total_usd_per_1k", "total_cost_saving_vs_full_strong_pct", "e2e_efficiency_score", "dual_fail_interception_rate_pct", "mcnemar_p_vs_full_strong"]
            ].to_string(index=False)
        )

    print("\n[14_lcb] Scale-Invariant Cross-Domain Covariate-Shift Ablation (BCB-Hard -> LCB-200):")
    print(
        si_abl_df[
            ["strategy", "pass_at_1_pct", "total_usd_per_1k", "total_cost_saving_vs_full_strong_pct", "large_route_pct", "dual_fail_interception_rate_pct", "delta_vs_random_pp", "regret_auc"]
        ].to_string(index=False)
    )

    print("\n[14_lcb] Error Taxonomy Shift (BigCodeBench-Hard -> LiveCodeBench-200):")
    print(shift_df.to_string(index=False))

    print("\n[14_lcb] Difficulty & Platform Breakdown:")
    print(sub_df.to_string(index=False))

    print("\n[14_lcb] LiveCodeBench-200 Weak-Start vs Full-Strong Summary:")
    print(
        sum_df[
            [
                "group",
                "strategy",
                "pass_at_1_pct",
                "delta_vs_full_strong_pp",
                "total_usd_per_1k",
                "total_cost_saving_vs_full_strong_pct",
                "e2e_efficiency_score",
                "dual_fail_interception_rate_pct",
                "delta_vs_random_pp",
            ]
        ].to_string(index=False)
    )


def _plot_lcb_curves(pr_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    r = pr_df["round_idx"].values
    ax.plot(r, pr_df["full_weak_pass_pct"], marker="o", lw=2.3, color="#2A9D8F", label="Full-Weak (Qwen C0 + Qwen T=4)")
    ax.plot(r, pr_df["weak_c0_always_ds_pass_pct"], marker="^", lw=2.3, color="#457B9D", label="Weak-C0 + Strong Repair (Qwen C0 + DS T=4)")
    ax.plot(r, pr_df["full_strong_pass_pct"], marker="s", lw=2.3, ls="--", color="#E76F51", label="Full-Strong Control (DS C0 + DS T=4)")
    for i in [0, 4]:
        ax.annotate(f"{pr_df['full_strong_pass_pct'].iloc[i]:.1f}%", (r[i], pr_df["full_strong_pass_pct"].iloc[i]), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5, color="#C4452B", fontweight="bold")
        ax.annotate(f"{pr_df['full_weak_pass_pct'].iloc[i]:.1f}%", (r[i], pr_df["full_weak_pass_pct"].iloc[i]), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=8.5, color="#1E7B70")
    ax.set_title("LiveCodeBench Medium+Hard (n=200): Multi-Round Pass@1 Curves", fontweight="bold")
    ax.set_xlabel("Repair Round $r$ ($r=0$: Initial Draft C0)")
    ax.set_ylabel("Cumulative Pass@1 (%)")
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.legend(loc="lower right", fontsize=8.5)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def _plot_lcb_pareto(sum_df: pd.DataFrame, band: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, ax = plt.subplots(figsize=(8.2, 5.4))
    ax.plot(band["total_usd_1k_mean"], band["pass_mean_pct"], ls="--", color="#6C757D", lw=1.7, label="Weak-Start Random (1000x Mean)")
    ax.fill_between(band["total_usd_1k_mean"], band["pass_ci95_low_pct"], band["pass_ci95_high_pct"], color="#ADB5BD", alpha=0.25, label="Random 95% CI")

    palette = {
        "0. Full-Strong Control": "#E76F51",
        "1. Weak-Start Boundary": "#2A9D8F",
        "3. Zero-Shot Rule": "#E9C46A",
        "4. Cross-Domain Frozen Router": "#264653",
        "5. Online Drift-Adaptive": "#8338EC",
        "6. Regret-Gated Cascade": "#E63946",
        "7. In-Domain Upper Bound": "#1D3557",
    }
    markers = {
        "0. Full-Strong Control": "X",
        "1. Weak-Start Boundary": "o",
        "3. Zero-Shot Rule": "^",
        "4. Cross-Domain Frozen Router": "D",
        "5. Online Drift-Adaptive": "P",
        "6. Regret-Gated Cascade": "*",
        "7. In-Domain Upper Bound": "s",
    }
    sub = sum_df[(~sum_df["strategy"].str.contains("Only")) & (sum_df["group"] != "2. Statistical Control")]
    seen: set[str] = set()
    for _, row in sub.iterrows():
        grp = str(row["group"])
        mk = markers.get(grp, "o")
        lbl = grp if grp not in seen else None
        seen.add(grp)
        ax.scatter(
            row["total_usd_per_1k"],
            row["pass_at_1_pct"],
            color=palette.get(grp, "#333333"),
            marker=mk,
            s=230 if mk in {"*", "X"} else 95,
            edgecolors="black",
            linewidths=0.75,
            zorder=5,
            label=lbl,
        )
        short = (
            str(row["strategy"])
            .replace("Full-Strong (DeepSeek C0 + DeepSeek T=4)", "Full-Strong (DS)")
            .replace("Full-Weak (Qwen C0 + Qwen T=4)", "Full-Weak (Qwen)")
            .replace("Weak-C0 + Always-Strong Repair (Qwen C0 + DS T=4)", "Qwen C0 + DS T=4")
            .replace("Weak-Start Zero-Shot CI-Progress Rule", "Zero-Shot Rule")
            .replace("Cross-Domain Frozen Regret-Router (", "Frozen ")
            .replace("Cross-Domain Frozen Regret-Gated Cascade (L2-LR, BCB->LCB)", "Frozen Cascade (BCB->LCB)")
            .replace("In-Domain 5-Fold Nested-CV Regret-Gated Cascade (L2-LR)", "In-Domain CV Cascade")
            .replace(" (BCB->LCB Streaming)", "")
            .replace(", BCB->LCB)", "")
        )
        ax.annotate(short, (row["total_usd_per_1k"], row["pass_at_1_pct"]), textcoords="offset points", xytext=(6, 4), fontsize=7.8)
    ax.set_title("LiveCodeBench Medium+Hard (n=200): Total E2E Cost-Accuracy Pareto", fontweight="bold")
    ax.set_xlabel("Total End-to-End Cost Including C0 (USD per 1k tasks)")
    ax.set_ylabel("Pass@1 (%)")
    ax.legend(loc="lower right", fontsize=7.6)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def _plot_lcb_shift_and_slices(shift_df: pd.DataFrame, sub_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.8))

    # Left: Error taxonomy shift
    x = np.arange(len(shift_df))
    w = 0.38
    axes[0].bar(x - w / 2, shift_df["bcb_hard_pct"], width=w, color="#457B9D", edgecolor="black", lw=0.6, label="BigCodeBench-Hard (Domain A)")
    axes[0].bar(x + w / 2, shift_df["lcb200_pct"], width=w, color="#E76F51", edgecolor="black", lw=0.6, label="LiveCodeBench-200 (Domain B)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(shift_df["error_category"], rotation=30, ha="right", fontsize=8.2)
    axes[0].set_ylabel("Share of Failing Qwen C0 Tasks (%)")
    axes[0].set_title("Cross-Domain CI Error Distribution Shift", fontweight="bold")
    axes[0].legend(fontsize=8.2)

    # Right: Difficulty & Platform Pass@1 breakdown
    xs = np.arange(len(sub_df))
    w2 = 0.25
    labels = [f"{r['slice_value'].title()}\n(n={int(r['n_tasks'])})" for _, r in sub_df.iterrows()]
    axes[1].bar(xs - w2, sub_df["full_weak_t4_pass_pct"], width=w2, color="#2A9D8F", edgecolor="black", lw=0.6, label="Full-Weak (Qwen T=4)")
    axes[1].bar(xs, sub_df["weak_c0_ds_t4_pass_pct"], width=w2, color="#457B9D", edgecolor="black", lw=0.6, label="Weak-C0 + DS T=4")
    axes[1].bar(xs + w2, sub_df["full_strong_t4_pass_pct"], width=w2, color="#E76F51", edgecolor="black", lw=0.6, label="Full-Strong (DS T=4)")
    axes[1].set_xticks(xs)
    axes[1].set_xticklabels(labels, fontsize=8.5)
    axes[1].set_ylabel("Pass@1 (%)")
    axes[1].set_title("LiveCodeBench-200 Pass@1 by Difficulty & Platform", fontweight="bold")
    axes[1].legend(fontsize=8.0)

    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def _plot_lcb_live(live_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.4))
    labels = ["Full-Strong\n(DS C0+T=4)", "Cross-Domain\n(Offline Sim)", "Cross-Domain\n(Live Hybrid API)"]
    colors = ["#E76F51", "#457B9D", "#2A9D8F"]
    for col, title, ax in [
        ("pass_at_1_pct", "LiveCodeBench-200 Pass@1 (%)", axes[0]),
        ("total_usd_per_1k", "Total E2E Cost Incl. C0 (USD/1k)", axes[1]),
        ("e2e_efficiency_score", "E2E Efficiency (Pass@1 / Total USD)", axes[2]),
    ]:
        vals = live_df[col].values
        bars = ax.bar(labels, vals, color=colors, width=0.52, edgecolor="black", lw=0.7)
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + 0.02 * max(1.0, float(np.max(vals))), f"{h:.2f}", ha="center", va="bottom", fontweight="bold")
        ax.set_title(title, fontweight="bold")
    fig.suptitle("LiveCodeBench-200 Zero-Shot Cross-Domain Live Hybrid Validation (Frozen BCB-Hard Router)", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


# ==============================================================================
# Mode 6: Real End-to-End Live Cross-Domain Hybrid Execution on LiveCodeBench-200
# ==============================================================================


def run_live_routed(args: argparse.Namespace) -> None:
    art_path = args.router_artifact or (RESULTS_DIR / "multiround" / "qwen_c0_e2e" / "weak_start_best_router_artifact.json")
    artifact = json.loads(art_path.read_text(encoding="utf-8"))
    route_tag = sanitize_model_tag(artifact.get("artifact_name", "weak_start_live"))
    out_path = LCB_WEAK_DIR / f"live_routed_{route_tag}.jsonl"

    qwen_cfg = load_model_config("qwen", thinking="disabled")
    ds_cfg = load_model_config("deepseek", thinking="disabled")

    tasks = load_lcb_tasks()
    task_map = {t["task_id"]: t for t in tasks}
    raw_map = {str(r["task_id"]): r for r in load_jsonl(LCB_WEAK_DIR / "raw_c0_qwen.jsonl") if r.get("task_id")}
    ev_map = {str(r["task_id"]): r for r in load_jsonl(LCB_WEAK_DIR / "eval_c0_qwen.jsonl") if r.get("task_id")}

    # Deterministic R1 Qwen probe cache (exact same Qwen C0 input at temp=0)
    r1_q_cache: dict[str, dict[str, Any]] = {}
    q_traj_path = LCB_WEAK_DIR / "trajectories_qwen.jsonl"
    if q_traj_path.exists():
        for (tid, r_i), rec in load_trajectory_index(q_traj_path).items():
            if r_i == 1:
                r1_q_cache[tid] = rec

    existing = load_trajectory_index(out_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(out_path, rec)
            existing[key] = rec

    all_ids = [t["task_id"] for t in tasks if t["task_id"] in raw_map and t["task_id"] in ev_map]
    failed_ids = [tid for tid in all_ids if int(ev_map[tid]["r0_pass"]) == 0]
    target_failed = failed_ids[: args.limit] if args.limit else failed_ids

    for tid in all_ids:
        if (tid, 0) not in existing:
            r0 = build_lcb_r0_record("qwen_c0_lcb200", route_tag, tid, raw_map[tid], ev_map[tid], "qwen")
            r0["router_prob"] = 0.0
            r0["router_action"] = "qwen_c0"
            _persist(r0)

    tau_e = float(artifact["tau_escalate"])
    tau_s = float(artifact["tau_stop"])
    max_rounds = int(artifact.get("max_rounds", 4))

    def _done(tid: str) -> bool:
        for r_i in range(max_rounds + 1):
            rec = existing.get((tid, r_i))
            if rec is None:
                return False
            if int(rec["passed"]) == 1 or rec.get("router_action") == "early_stop_dualfail":
                return True
        return True

    pending = [tid for tid in target_failed if not _done(tid)]
    print(
        f"[14_lcb_live] LiveCodeBench-200 Cross-Domain Live E2E | artifact={art_path.name} | "
        f"tau_e={tau_e:.3f}, tau_s={tau_s:.3f} | Failed Qwen C0={len(target_failed)} | Pending={len(pending)}"
    )

    def _run_one(tid: str) -> None:
        task = task_map[tid]
        tpath = _get_tests_path(task)
        q_cli = create_openai_client(qwen_cfg, timeout=args.timeout)
        d_cli = create_openai_client(ds_cfg, timeout=args.timeout)

        history = [existing[(tid, 0)]]
        if int(history[0]["passed"]) == 1:
            return

        escalated = False
        for r_idx in range(1, max_rounds + 1):
            prev_done = existing.get((tid, r_idx))
            if prev_done is not None:
                history.append(prev_done)
                if prev_done.get("round_model_alias") == "deepseek":
                    escalated = True
                if int(prev_done["passed"]) == 1 or prev_done.get("router_action") == "early_stop_dualfail":
                    return
                continue

            prev_state = history[-1]
            p_reg = predict_router_proba(artifact, prev_state, r_idx)

            if r_idx == 1 and not escalated:
                chosen, action = "qwen", "qwen_probe"
            elif escalated:
                chosen, action = "deepseek", "deepseek_continue"
            elif p_reg >= tau_e:
                chosen, action, escalated = "deepseek", "escalate_deepseek", True
            elif p_reg < tau_s:
                stop_rec = {
                    **prev_state,
                    "model_tag": route_tag,
                    "round_idx": r_idx,
                    "round_model_alias": "none",
                    "round_model_name": "early_stop",
                    "status": "early_stop_dualfail",
                    "passed": 0,
                    "early_exit": True,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "reasoning_tokens": 0,
                    "total_tokens": 0,
                    "cost_usd": 0.0,
                    "latency_sec": 0.0,
                    "eval_sec": 0.0,
                    "router_prob": float(p_reg),
                    "router_action": "early_stop_dualfail",
                    "timestamp": datetime.now(UTC).isoformat(),
                }
                _persist(stop_rec)
                return
            else:
                chosen, action = "qwen", "qwen_continue"

            if r_idx == 1 and chosen == "qwen" and tid in r1_q_cache:
                cached = dict(r1_q_cache[tid])
                cached["model_tag"] = route_tag
                cached["router_prob"] = float(p_reg)
                cached["router_action"] = action
                _persist(cached)
                history.append(cached)
                if int(cached["passed"]) == 1:
                    return
                continue

            cfg = qwen_cfg if chosen == "qwen" else ds_cfg
            cli = q_cli if chosen == "qwen" else d_cli
            messages, base_rec, reverted = build_lcb_repair_messages(
                instruct_prompt=task["instruct_prompt"],
                history=history,
                next_round_idx=r_idx,
                max_trace_chars=1000,
            )
            res = call_chat_completion(
                client=cli,
                model_name=cfg.model_name,
                messages=messages,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                thinking=cfg.thinking,
            )
            code = _extract_lcb_code(res.raw_response, task)
            ev = evaluate_lcb_solution(code, tpath, timeout=args.eval_timeout)
            passed = int(ev["passed"])
            diag = compute_lcb_ci_diagnostics(
                passed=passed,
                status=str(ev["status"]),
                raw_error=str(ev.get("error", "")),
                tests_run=int(ev.get("tests_run", 0)),
                num_failures=int(ev.get("num_failures", 0)),
                num_errors=int(ev.get("num_errors", 0)),
            )
            prog = compute_progress_features(
                prev_rec=history[-1],
                curr_diag=diag,
                curr_passed=passed,
                curr_code=code,
                source_code=str(base_rec.get("extracted_code", "")),
            )
            rec = {
                "task_id": tid,
                "split": "qwen_c0_lcb200",
                "model_tag": route_tag,
                "round_idx": r_idx,
                "round_model_alias": cfg.alias,
                "round_model_name": cfg.model_name,
                "round_thinking": cfg.thinking or "disabled",
                "is_bootstrapped": False,
                "reverted_to_best": bool(reverted),
                "source_round_idx": int(base_rec["round_idx"]),
                "passed": passed,
                "status": str(ev["status"]),
                "early_exit": bool(passed == 1),
                "prompt_tokens": int(res.prompt_tokens),
                "completion_tokens": int(res.completion_tokens),
                "reasoning_tokens": int(res.reasoning_tokens),
                "total_tokens": int(res.total_tokens),
                "cost_usd": float(compute_usd_cost(cfg.alias, res.prompt_tokens, res.completion_tokens)),
                "latency_sec": float(res.latency_sec),
                "eval_sec": float(ev.get("eval_sec", 0.0)),
                "finish_reason": res.finish_reason,
                "extracted_code": code,
                "raw_error": str(ev.get("error", "")),
                **diag,
                **prog,
                "router_prob": float(p_reg),
                "router_action": action,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            _persist(rec)
            history.append(rec)
            if passed == 1:
                return

    if pending:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_run_one, tid): tid for tid in pending}
            for fut in tqdm(as_completed(futs), total=len(futs), desc="LCB Cross-Domain Live E2E"):
                fut.result()

    S11._print_trajectory_summary("qwen_c0_lcb200", route_tag, all_ids, existing, max_rounds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 14: LiveCodeBench Medium+Hard (n=200) Cross-Domain Validation.")
    parser.add_argument(
        "--mode",
        choices=["prepare-data", "prepare-c0", "collect", "export", "analyze", "live-routed"],
        required=True,
    )
    parser.add_argument("--n-tasks", type=int, default=200)
    parser.add_argument("--c0-model", choices=["qwen", "deepseek"], default="qwen")
    parser.add_argument("--track", choices=["weak_start", "full_strong"], default="weak_start")
    parser.add_argument("--model", choices=["qwen", "deepseek"], default="qwen")
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--eval-timeout", type=float, default=15.0)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--eval-workers", type=int, default=6)
    parser.add_argument("--mc-runs", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--router-artifact", type=Path, default=None)
    parser.add_argument("--live-jsonl", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.mode == "prepare-data":
        run_prepare_data(args)
    elif args.mode == "prepare-c0":
        run_prepare_c0(args)
    elif args.mode == "collect":
        run_collect(args)
    elif args.mode == "export":
        run_export(args)
    elif args.mode == "analyze":
        run_analyze(args)
    elif args.mode == "live-routed":
        run_live_routed(args)
    else:
        raise ValueError(args.mode)


if __name__ == "__main__":
    main()
