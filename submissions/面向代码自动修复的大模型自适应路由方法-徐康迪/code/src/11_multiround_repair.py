# ruff: noqa: N999
"""Stage 11 (Phase 5): Multi-Round Adaptive CI Repair Engine & Live Routed Executor.

Upgrades Phase 3/4 single-round CI repair to multi-round iterative repair (T_max = 4
with immediate Early Exit on test pass), while 100% reusing existing Round 0 and Round 1
logs via `--bootstrap-r1` to eliminate redundant API spend.

Modes:
  --mode collect       Bootstrap R0/R1 and execute iterative repair for rounds r = 2..T_max
                       (or r = 1..T_max for new models / --thinking low).
  --mode export        Build task-level wide summary (`dataset_multiround_{split}.csv`) and
                       round-level decision table (`steps_multiround_{split}.csv`).
  --mode live-routed   Execute an end-to-end live hybrid multi-round trajectory on Holdout-200
                       using a frozen or online router artifact exported by Stage 12.

Engineering guarantees:
  - Strictly read-only with respect to all Phase 1-4 files (`src/01`-`src/10`, `data/raw_*`,
    `data/repair_b2_*`, `data/eval_*`, `data/dataset_*`, `data/holdout200/*`, `results/*`).
  - All new data written exclusively under `data/multiround/{hard148,holdout200}/`.
  - Supports `--limit N`, `--workers W`, checkpoint/resume by `(task_id, round_idx)` with
    zero duplicate records, `temperature=0.0`, `src/utils.py` API wrapper, and `src/03_evaluate.py`
    Windows-safe isolated sandbox.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from tqdm import tqdm

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import (
    DATA_DIR,
    append_jsonl_record,
    call_chat_completion,
    create_openai_client,
    extract_python_code,
    load_bigcodebench_hard,
    load_jsonl,
    load_model_config,
    sanitize_model_tag,
)

# Published uncached pay-as-you-go API pricing (USD per 1M tokens), matching Stages 05/07/08/09
MODEL_PRICING_USD_PER_1M: dict[str, dict[str, float]] = {
    "qwen": {"input": 0.30, "output": 1.50},
    "deepseek": {"input": 1.32, "output": 3.96},
}

MULTIROUND_DATA_ROOT = DATA_DIR / "multiround"

STATIC_FEATURE_COLS = [
    "cyclomatic_complexity",
    "loc",
    "ast_max_depth",
    "external_api_calls",
    "ruff_warnings",
]


def _load_stage_module(name: str, rel_path: str):
    path = PROJECT_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_EVAL_MOD = _load_stage_module("stage03_evaluate", "src/03_evaluate.py")
_REPAIR_MOD = _load_stage_module("stage06_repair_ci", "src/06_repair_ci.py")

evaluate_solution = _EVAL_MOD.evaluate_solution
parse_error_signature = _REPAIR_MOD.parse_error_signature
_clean_traceback_text = _REPAIR_MOD._clean_traceback_text
ERROR_CATEGORIES = _REPAIR_MOD.ERROR_CATEGORIES

MULTIROUND_SYSTEM_PROMPT = (
    "You are a senior Python software engineer performing iterative CI-guided bug repair.\n"
    "Inspect the task specification, the current candidate implementation, the latest CI "
    "unit-test failure traceback, and the concise history of previous repair attempts.\n"
    "Rules:\n"
    "1. Satisfy EVERY requirement in the task specification (return types, edge cases, "
    "exceptions, formatting, and third-party library usage).\n"
    "2. Fix the root cause revealed by the latest traceback — do NOT hardcode test values "
    "or bypass assertions.\n"
    "3. Avoid repeating previously ineffective edits, and do NOT break unit tests that "
    "already pass.\n"
    "4. Preserve the exact function signature and include all required imports.\n\n"
    "Be concise: write at most 2-3 brief sentences summarizing your fix (or no prose), "
    "followed immediately by the complete, self-contained repaired Python code inside a "
    "single ```python ... ``` code block."
)


def compute_usd_cost(model_alias: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Compute exact USD cost from prompt and completion tokens."""
    key = sanitize_model_tag(model_alias)
    if key not in MODEL_PRICING_USD_PER_1M:
        if key.startswith("deepseek"):
            key = "deepseek"
        elif key.startswith("qwen"):
            key = "qwen"
    rates = MODEL_PRICING_USD_PER_1M.get(key, {"input": 1.0, "output": 3.0})
    return (float(prompt_tokens) * rates["input"] + float(completion_tokens) * rates["output"]) / 1e6


def get_split_paths(split: str) -> dict[str, Path | None]:
    """Return read-only Phase 1-4 source paths and isolated Phase 5 output dir for a split."""
    if split == "hard148":
        return {
            "tasks": DATA_DIR / "bigcodebench_hard.jsonl",
            "raw_c0": DATA_DIR / "raw_c0_deepseek.jsonl",
            "eval_c0": DATA_DIR / "eval_deepseek.jsonl",
            "r0_diag": DATA_DIR / "r0_fail_diagnostics_deepseek.jsonl",
            "static_csv": DATA_DIR / "dataset_b2_repair.csv",
            "r1_dir": DATA_DIR,
            "out_dir": MULTIROUND_DATA_ROOT / "hard148",
        }
    if split == "holdout200":
        hdir = DATA_DIR / "holdout200"
        return {
            "tasks": hdir / "bigcodebench_holdout200.jsonl",
            "raw_c0": hdir / "raw_c0_deepseek.jsonl",
            "eval_c0": hdir / "eval_c0_deepseek.jsonl",
            "r0_diag": None,
            "static_csv": hdir / "dataset_b2_holdout200.csv",
            "r1_dir": hdir,
            "out_dir": MULTIROUND_DATA_ROOT / "holdout200",
        }
    raise ValueError(f"Unsupported split '{split}'. Expected 'hard148' or 'holdout200'.")


def load_split_tasks(split: str) -> list[dict[str, Any]]:
    if split == "hard148":
        return load_bigcodebench_hard()
    paths = get_split_paths(split)
    tpath = paths["tasks"]
    if tpath is None or not tpath.exists():
        raise FileNotFoundError(f"Tasks snapshot not found for split '{split}': {tpath}")
    return load_jsonl(tpath)


def _coarse_error_class(passed: int, error_is_assertion: int) -> str:
    if passed == 1:
        return "Pass"
    return "Assert" if error_is_assertion == 1 else "RT"


def compute_ci_diagnostics(
    passed: int,
    status: str,
    raw_error: str,
    tests_run: int,
    num_failures: int,
    num_errors: int,
    max_trace_chars: int = 1000,
) -> dict[str, Any]:
    """Compute standardized per-round CI diagnostic features."""
    passed_i = int(passed)
    tr = max(0, int(tests_run))
    nf = max(0, int(num_failures))
    ne = max(0, int(num_errors))

    if passed_i == 1:
        return {
            "error_category": "Passed",
            "exception_type": "None",
            "failed_test_name": "",
            "cleaned_traceback": "",
            "raw_error_len": 0,
            "cleaned_trace_len": 0,
            "traceback_lines": 0,
            "traceback_depth": 0,
            "has_task_func_frame": 0,
            "error_is_assertion": 0,
            "error_is_runtime": 0,
            "error_is_timeout_or_import": 0,
            "tests_run": tr,
            "num_failures": 0,
            "num_errors": 0,
            "failed_tests_count": 0,
            "fail_ratio": 0.0,
        }

    sig = parse_error_signature(
        r0_status=status,
        r0_error=raw_error,
        max_trace_chars=max_trace_chars,
    )
    failed_cnt = nf + ne
    if failed_cnt <= 0:
        failed_cnt = 1
    if tr > 0:
        fail_ratio = round(min(1.0, failed_cnt / float(tr)), 4)
    else:
        fail_ratio = 1.0

    return {
        "error_category": sig["error_category"],
        "exception_type": sig["exception_type"],
        "failed_test_name": sig["failed_test_name"],
        "cleaned_traceback": sig["cleaned_traceback"],
        "raw_error_len": int(sig["raw_error_len"]),
        "cleaned_trace_len": int(sig["cleaned_trace_len"]),
        "traceback_lines": int(sig["traceback_lines"]),
        "traceback_depth": int(sig["traceback_depth"]),
        "has_task_func_frame": int(sig["has_task_func_frame"]),
        "error_is_assertion": int(sig["error_is_assertion"]),
        "error_is_runtime": int(sig["error_is_runtime"]),
        "error_is_timeout_or_import": int(sig["error_is_timeout_or_import"]),
        "tests_run": tr,
        "num_failures": nf,
        "num_errors": ne,
        "failed_tests_count": int(failed_cnt),
        "fail_ratio": float(fail_ratio),
    }


def compute_progress_features(
    prev_rec: dict[str, Any] | None,
    curr_diag: dict[str, Any],
    curr_passed: int,
    curr_code: str,
    source_code: str | None = None,
) -> dict[str, Any]:
    """Compute cross-round dynamic progress features comparing round r vs round r-1."""
    curr_coarse = _coarse_error_class(curr_passed, curr_diag["error_is_assertion"])
    if prev_rec is None:
        return {
            "prev_failed_tests_count": int(curr_diag["failed_tests_count"]),
            "delta_failed_tests": 0,
            "progress_state": "same",
            "stagnation_rounds": 0,
            "error_transition": f"Init->{curr_coarse}",
            "code_changed": 0,
        }

    prev_failed = int(prev_rec["failed_tests_count"])
    curr_failed = int(curr_diag["failed_tests_count"])
    prev_tr = int(prev_rec.get("tests_run", 0))
    curr_tr = int(curr_diag["tests_run"])
    prev_stag = int(prev_rec.get("stagnation_rounds", 0))
    prev_coarse = _coarse_error_class(
        int(prev_rec.get("passed", 0)),
        int(prev_rec.get("error_is_assertion", 0)),
    )

    delta_failed = prev_failed - curr_failed  # Positive => Better

    if curr_passed == 1:
        progress_state = "better"
    elif prev_tr > 0 and curr_tr == 0:
        # Broke execution / syntax / timeout where tests previously ran
        progress_state = "worse"
    elif prev_tr == 0 and curr_tr > 0:
        # Recovered from syntax/import/timeout crash into runnable tests
        progress_state = "better"
    elif delta_failed > 0:
        progress_state = "better"
    elif delta_failed < 0:
        progress_state = "worse"
    else:
        progress_state = "same"

    stagnation_rounds = 0 if (curr_passed == 1 or progress_state == "better") else (prev_stag + 1)

    ref_code = source_code if source_code is not None else str(prev_rec.get("extracted_code", ""))
    code_changed = int(curr_code.strip() != ref_code.strip())

    return {
        "prev_failed_tests_count": prev_failed,
        "delta_failed_tests": int(delta_failed),
        "progress_state": progress_state,
        "stagnation_rounds": int(stagnation_rounds),
        "error_transition": f"{prev_coarse}->{curr_coarse}",
        "code_changed": code_changed,
    }


def _attempt_quality_key(rec: dict[str, Any]) -> tuple[int, int, float, int, int]:
    """Lower tuple is better: pass > runnable > lower fail_ratio > fewer failed tests > newer round."""
    passed = int(rec.get("passed", 0))
    status = str(rec.get("status", "fail")).lower()
    tr = int(rec.get("tests_run", 0))
    broken = int(status in {"syntax_error", "empty", "timeout"} or (passed == 0 and tr == 0))
    fail_ratio = float(rec.get("fail_ratio", 1.0))
    failed_cnt = int(rec.get("failed_tests_count", 999))
    r_idx = int(rec.get("round_idx", 0))
    return (0 if passed == 1 else 1, broken, fail_ratio, failed_cnt, -r_idx)


def select_base_attempt(history: list[dict[str, Any]]) -> tuple[dict[str, Any], bool]:
    """Select C_{r-1}, or roll back to C_best if C_{r-1} broke syntax or regressed significantly."""
    latest = history[-1]
    best = min(history, key=_attempt_quality_key)

    if best["round_idx"] == latest["round_idx"]:
        return latest, False

    latest_status = str(latest.get("status", "fail")).lower()
    latest_tr = int(latest.get("tests_run", 0))
    best_tr = int(best.get("tests_run", 0))
    latest_failed = int(latest.get("failed_tests_count", 0))
    best_failed = int(best.get("failed_tests_count", 0))

    should_revert = (
        latest_status in {"syntax_error", "empty"}
        or (best_tr > 0 and latest_tr == 0)
        or (latest_failed >= best_failed + 2)
    )
    if should_revert:
        return best, True
    return latest, False


def build_multiround_repair_messages(
    instruct_prompt: str,
    history: list[dict[str, Any]],
    next_round_idx: int,
    max_trace_chars: int = 1000,
) -> tuple[list[dict[str, str]], dict[str, Any], bool]:
    """Build multi-round CI repair prompt with rollback support and concise attempt history."""
    base_rec, reverted = select_base_attempt(history)
    latest_rec = history[-1]

    base_code = str(base_rec.get("extracted_code", "")).strip()
    base_trace = _clean_traceback_text(
        str(base_rec.get("raw_error", "") or base_rec.get("cleaned_traceback", "")),
        max_chars=max_trace_chars,
    )

    history_lines: list[str] = []
    for rec in history:
        r_idx = int(rec["round_idx"])
        cat = rec.get("error_category", "OtherRuntime")
        exc_type = rec.get("exception_type", "UnknownError")
        f_cnt = int(rec.get("failed_tests_count", 0))
        t_run = int(rec.get("tests_run", 0))
        prog = rec.get("progress_state", "same")
        mdl = rec.get("round_model_alias", rec.get("model_tag", "c0"))
        if r_idx == 0:
            history_lines.append(
                f"- Round 0 (C0 initial): {cat} ({exc_type}), failed_tests={f_cnt}/{t_run}"
            )
        else:
            changed = "changed" if int(rec.get("code_changed", 1)) == 1 else "unchanged"
            history_lines.append(
                f"- Round {r_idx} ({mdl}): {cat} ({exc_type}), failed_tests={f_cnt}/{t_run}, "
                f"progress={prog}, code={changed}"
            )
    history_block = "\n".join(history_lines)

    rollback_section = ""
    if reverted:
        latest_trace_short = _clean_traceback_text(
            str(latest_rec.get("raw_error", "") or latest_rec.get("cleaned_traceback", "")),
            max_chars=350,
        )
        rollback_section = (
            f"\n> **Rollback Notice**: Round {latest_rec['round_idx']} regressed "
            f"(status={latest_rec.get('status')}, {latest_rec.get('error_category')}, "
            f"failed_tests={latest_rec.get('failed_tests_count')}/{latest_rec.get('tests_run')}). "
            f"We reverted to the best prior candidate from **Round {base_rec['round_idx']}** "
            f"(failed_tests={base_rec.get('failed_tests_count')}/{base_rec.get('tests_run')}).\n"
            f"> Brief failure of reverted Round {latest_rec['round_idx']} (avoid repeating):\n"
            f"```text\n{latest_trace_short}\n```\n"
        )

    user_content = (
        f"### Task Specification\n"
        f"{instruct_prompt.strip()}\n\n"
        f"### Current Candidate Implementation (from Round {base_rec['round_idx']}, preparing Round {next_round_idx})\n"
        f"{rollback_section}"
        f"```python\n"
        f"{base_code}\n"
        f"```\n\n"
        f"### Latest CI Test Execution Feedback (Round {base_rec['round_idx']})\n"
        f"- Test Status: {base_rec.get('status', 'fail')}\n"
        f"- Error Category: {base_rec.get('error_category')} ({base_rec.get('exception_type')})\n"
        f"- Failed Tests: {base_rec.get('failed_tests_count')} / {base_rec.get('tests_run')} "
        f"(failed test: {base_rec.get('failed_test_name', 'unknown')})\n"
        f"- Traceback (concise tail):\n"
        f"```text\n"
        f"{base_trace}\n"
        f"```\n\n"
        f"### Prior Attempt History\n"
        f"{history_block}\n\n"
        f"Instructions for Round {next_round_idx}: Fix the root cause of the failure above. "
        f"Avoid repeating previously ineffective edits, and do NOT break unit tests that already pass. "
        f"Keep any explanation to at most 2-3 brief sentences and output the complete, self-contained "
        f"repaired Python code inside a single ```python ... ``` code block."
    )

    messages = [
        {"role": "system", "content": MULTIROUND_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
    return messages, base_rec, reverted


def build_r0_record(
    split: str,
    model_tag: str,
    task_id: str,
    c0_rec: dict[str, Any],
    ev0_rec: dict[str, Any],
    r0_diag_rec: dict[str, Any] | None,
) -> dict[str, Any]:
    """Normalize existing Round 0 C0 generation + eval into a standard trajectory record."""
    r0_pass = int(ev0_rec["r0_pass"])
    r0_status = str(ev0_rec.get("r0_status", "pass" if r0_pass == 1 else "fail"))
    r0_error = str(ev0_rec.get("r0_error", ""))
    r0_tests_run = int(ev0_rec.get("r0_tests_run", 0))

    if r0_pass == 1:
        nf, ne = 0, 0
    elif "r0_num_failures" in ev0_rec and "r0_num_errors" in ev0_rec:
        nf = int(ev0_rec["r0_num_failures"])
        ne = int(ev0_rec["r0_num_errors"])
    elif r0_diag_rec is not None:
        nf = int(r0_diag_rec.get("r0_num_failures", 0))
        ne = int(r0_diag_rec.get("r0_num_errors", 0))
        if r0_tests_run == 0 and int(r0_diag_rec.get("r0_probe_tests_run", 0)) > 0:
            r0_tests_run = int(r0_diag_rec["r0_probe_tests_run"])
    else:
        sig_tmp = parse_error_signature(r0_status=r0_status, r0_error=r0_error)
        nf = 1 if sig_tmp["error_is_assertion"] else 0
        ne = 0 if sig_tmp["error_is_assertion"] else 1

    diag = compute_ci_diagnostics(
        passed=r0_pass,
        status=r0_status,
        raw_error=r0_error,
        tests_run=r0_tests_run,
        num_failures=nf,
        num_errors=ne,
    )
    prog = compute_progress_features(
        prev_rec=None,
        curr_diag=diag,
        curr_passed=r0_pass,
        curr_code=str(c0_rec.get("extracted_code", "")),
    )

    p_tok = int(c0_rec.get("prompt_tokens", 0))
    c_tok = int(c0_rec.get("completion_tokens", 0))
    t_tok = int(c0_rec.get("total_tokens", p_tok + c_tok))
    c0_alias = sanitize_model_tag(str(c0_rec.get("model_alias", "deepseek")))

    return {
        "task_id": task_id,
        "split": split,
        "model_tag": model_tag,
        "round_idx": 0,
        "round_model_alias": c0_alias,
        "round_model_name": str(c0_rec.get("model_name", c0_alias)),
        "round_thinking": "disabled",
        "is_bootstrapped": True,
        "reverted_to_best": False,
        "source_round_idx": 0,
        "passed": r0_pass,
        "status": r0_status,
        "early_exit": bool(r0_pass == 1),
        "prompt_tokens": p_tok,
        "completion_tokens": c_tok,
        "reasoning_tokens": 0,
        "total_tokens": t_tok,
        "cost_usd": compute_usd_cost(c0_alias, p_tok, c_tok),
        "latency_sec": float(c0_rec.get("latency_sec", 0.0)),
        "eval_sec": float(ev0_rec.get("r0_eval_sec", 0.0)),
        "finish_reason": c0_rec.get("finish_reason", "stop"),
        "extracted_code": str(c0_rec.get("extracted_code", "")),
        "raw_error": r0_error,
        **diag,
        **prog,
        "timestamp": str(ev0_rec.get("timestamp", datetime.now(UTC).isoformat())),
    }


def build_bootstrapped_r1_record(
    split: str,
    model_tag: str,
    task_id: str,
    r0_rec: dict[str, Any],
    rep_rec: dict[str, Any],
    ev_rec: dict[str, Any],
) -> dict[str, Any]:
    """Normalize existing Phase 3/4 Round 1 repair + eval logs into a trajectory record."""
    r1_pass = int(ev_rec["repair_pass"])
    r1_status = str(ev_rec.get("repair_status", "pass" if r1_pass == 1 else "fail"))
    r1_error = str(ev_rec.get("repair_error", ""))
    r1_tests_run = int(ev_rec.get("repair_tests_run", 0))
    r1_nf = int(ev_rec.get("repair_num_failures", 0))
    r1_ne = int(ev_rec.get("repair_num_errors", 0))

    diag = compute_ci_diagnostics(
        passed=r1_pass,
        status=r1_status,
        raw_error=r1_error,
        tests_run=r1_tests_run,
        num_failures=r1_nf,
        num_errors=r1_ne,
    )
    code_r1 = str(rep_rec.get("extracted_code", ""))
    prog = compute_progress_features(
        prev_rec=r0_rec,
        curr_diag=diag,
        curr_passed=r1_pass,
        curr_code=code_r1,
        source_code=str(r0_rec.get("extracted_code", "")),
    )

    p_tok = int(rep_rec.get("prompt_tokens", 0))
    c_tok = int(rep_rec.get("completion_tokens", 0))
    r_tok = int(rep_rec.get("reasoning_tokens", 0))
    t_tok = int(rep_rec.get("total_tokens", p_tok + c_tok))
    alias = sanitize_model_tag(str(rep_rec.get("repair_model_alias", model_tag)))

    return {
        "task_id": task_id,
        "split": split,
        "model_tag": model_tag,
        "round_idx": 1,
        "round_model_alias": alias,
        "round_model_name": str(rep_rec.get("repair_model_name", alias)),
        "round_thinking": str(rep_rec.get("repair_thinking", "disabled")),
        "is_bootstrapped": True,
        "reverted_to_best": False,
        "source_round_idx": 0,
        "passed": r1_pass,
        "status": r1_status,
        "early_exit": bool(r1_pass == 1),
        "prompt_tokens": p_tok,
        "completion_tokens": c_tok,
        "reasoning_tokens": r_tok,
        "total_tokens": t_tok,
        "cost_usd": compute_usd_cost(alias, p_tok, c_tok),
        "latency_sec": float(rep_rec.get("latency_sec", 0.0)),
        "eval_sec": float(ev_rec.get("repair_eval_sec", 0.0)),
        "finish_reason": rep_rec.get("finish_reason", "stop"),
        "extracted_code": code_r1,
        "raw_error": r1_error,
        **diag,
        **prog,
        "timestamp": str(ev_rec.get("timestamp", datetime.now(UTC).isoformat())),
    }


def load_trajectory_index(path: Path) -> dict[tuple[str, int], dict[str, Any]]:
    """Load existing trajectory JSONL deduplicated by (task_id, round_idx)."""
    index: dict[tuple[str, int], dict[str, Any]] = {}
    for rec in load_jsonl(path):
        tid = rec.get("task_id")
        r_idx = rec.get("round_idx")
        if tid is not None and r_idx is not None:
            index[(str(tid), int(r_idx))] = rec
    return index


def run_collect_mode(args: argparse.Namespace) -> None:
    """Collect multi-round repair trajectories for a single repair model on hard148 or holdout200."""
    split = args.split
    paths = get_split_paths(split)
    out_dir = paths["out_dir"]
    assert out_dir is not None
    out_dir.mkdir(parents=True, exist_ok=True)

    thinking_arg = None if args.thinking in {None, "auto"} else args.thinking
    config = load_model_config(
        model_alias=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
        model_name=args.model_name,
        thinking=thinking_arg,
    )
    if args.model_tag:
        model_tag = sanitize_model_tag(args.model_tag)
    elif config.thinking and config.thinking not in {"disabled", "auto"}:
        model_tag = sanitize_model_tag(f"{config.alias}_think{config.thinking}")
    else:
        model_tag = config.alias

    traj_path = args.output or (out_dir / f"trajectories_{model_tag}.jsonl")

    tasks = load_split_tasks(split)
    task_map = {t["task_id"]: t for t in tasks}

    raw_c0_map = {
        str(r["task_id"]): r
        for r in load_jsonl(paths["raw_c0"])
        if r.get("task_id") and (r.get("extracted_code") or "").strip()
    }
    eval_c0_map = {
        str(r["task_id"]): r
        for r in load_jsonl(paths["eval_c0"])
        if r.get("task_id") and "r0_pass" in r
    }
    r0_diag_map: dict[str, dict[str, Any]] = {}
    if paths["r0_diag"] is not None and paths["r0_diag"].exists():
        r0_diag_map = {
            str(r["task_id"]): r for r in load_jsonl(paths["r0_diag"]) if r.get("task_id")
        }

    # Optional R1 bootstrap maps (only for standard no-think qwen/deepseek)
    r1_rep_map: dict[str, dict[str, Any]] = {}
    r1_ev_map: dict[str, dict[str, Any]] = {}
    can_bootstrap_r1 = (
        args.bootstrap_r1
        and model_tag in {"qwen", "deepseek"}
        and (config.thinking in {None, "disabled", "auto"})
    )
    if can_bootstrap_r1:
        r1_dir = paths["r1_dir"]
        assert r1_dir is not None
        r1_rep_path = r1_dir / f"repair_b2_{model_tag}.jsonl"
        r1_ev_path = r1_dir / f"eval_b2_{model_tag}.jsonl"
        if r1_rep_path.exists() and r1_ev_path.exists():
            r1_rep_map = {
                str(r["task_id"]): r for r in load_jsonl(r1_rep_path) if r.get("task_id")
            }
            r1_ev_map = {
                str(r["task_id"]): r for r in load_jsonl(r1_ev_path) if r.get("task_id")
            }
        else:
            print(
                f"[11_multiround] Warning: --bootstrap-r1 requested but {r1_rep_path.name} or "
                f"{r1_ev_path.name} missing; will run R1 live."
            )
            can_bootstrap_r1 = False

    # Load existing checkpoint index
    existing = load_trajectory_index(traj_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(traj_path, rec)
            existing[key] = rec

    all_task_ids = [
        t["task_id"] for t in tasks if t["task_id"] in raw_c0_map and t["task_id"] in eval_c0_map
    ]
    failed_task_ids = [tid for tid in all_task_ids if int(eval_c0_map[tid]["r0_pass"]) == 0]

    # Step 1: Always materialize R0 (for all tasks or limited subset) and R1 bootstrap (zero API cost)
    bootstrap_task_ids = all_task_ids
    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("--limit must be a positive integer.")
        # For --limit N smoke testing, target the first N failed tasks (+ keep all R0 passed untouched)
        target_failed_ids = failed_task_ids[: args.limit]
        bootstrap_task_ids = target_failed_ids
    else:
        target_failed_ids = failed_task_ids

    r0_new = 0
    r1_boot_new = 0
    for tid in bootstrap_task_ids:
        if (tid, 0) not in existing:
            r0_rec = build_r0_record(
                split=split,
                model_tag=model_tag,
                task_id=tid,
                c0_rec=raw_c0_map[tid],
                ev0_rec=eval_c0_map[tid],
                r0_diag_rec=r0_diag_map.get(tid),
            )
            _persist(r0_rec)
            r0_new += 1

        r0_rec = existing[(tid, 0)]
        if (
            can_bootstrap_r1
            and int(r0_rec["passed"]) == 0
            and (tid, 1) not in existing
            and tid in r1_rep_map
            and tid in r1_ev_map
        ):
            r1_rec = build_bootstrapped_r1_record(
                split=split,
                model_tag=model_tag,
                task_id=tid,
                r0_rec=r0_rec,
                rep_rec=r1_rep_map[tid],
                ev_rec=r1_ev_map[tid],
            )
            _persist(r1_rec)
            r1_boot_new += 1

    print(
        f"[11_multiround] Split={split} | ModelTag={model_tag} ({config.model_name}, "
        f"thinking={config.thinking or 'auto'}) | MaxRounds={args.max_rounds}\n"
        f"[11_multiround] Bootstrapped new R0={r0_new}, R1={r1_boot_new} | "
        f"Target failed tasks={len(target_failed_ids)} | Workers={args.workers}\n"
        f"[11_multiround] Output: {traj_path}"
    )

    if args.bootstrap_only:
        _print_trajectory_summary(split, model_tag, all_task_ids, existing, args.max_rounds)
        return

    # Step 2: Determine which failed tasks still need rounds r <= max_rounds
    def _needs_more_rounds(tid: str) -> bool:
        for r_idx in range(args.max_rounds + 1):
            rec = existing.get((tid, r_idx))
            if rec is None:
                return True
            if int(rec["passed"]) == 1:
                return False  # Early Exit already achieved!
        return False

    pending_task_ids = [tid for tid in target_failed_ids if _needs_more_rounds(tid)]
    print(
        f"[11_multiround] Tasks already finished (passed or reached r={args.max_rounds}): "
        f"{len(target_failed_ids) - len(pending_task_ids)} | Pending tasks: {len(pending_task_ids)}"
    )

    if not pending_task_ids:
        _print_trajectory_summary(split, model_tag, all_task_ids, existing, args.max_rounds)
        return

    stats_lock = threading.Lock()
    session_calls = 0
    session_passes = 0
    session_tokens = 0
    session_cost = 0.0
    session_errors = 0

    def _run_task_rounds(tid: str) -> None:
        nonlocal session_calls, session_passes, session_tokens, session_cost, session_errors
        task = task_map[tid]
        entry_point = task.get("entry_point", "task_func")
        client = create_openai_client(config, timeout=args.timeout)

        # Gather existing sequential history for this task
        history: list[dict[str, Any]] = []
        r0 = existing[(tid, 0)]
        history.append(r0)
        if int(r0["passed"]) == 1:
            return

        for r_idx in range(1, args.max_rounds + 1):
            prev_existing = existing.get((tid, r_idx))
            if prev_existing is not None:
                history.append(prev_existing)
                if int(prev_existing["passed"]) == 1:
                    return  # Early Exit
                continue

            # Execute live API repair for round r_idx
            messages, base_rec, reverted = build_multiround_repair_messages(
                instruct_prompt=task["instruct_prompt"],
                history=history,
                next_round_idx=r_idx,
                max_trace_chars=args.max_trace_chars,
            )
            try:
                res = call_chat_completion(
                    client=client,
                    model_name=config.model_name,
                    messages=messages,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    thinking=config.thinking,
                )
            except Exception as exc:  # noqa: BLE001
                with stats_lock:
                    session_errors += 1
                tqdm.write(f"[Error] {tid} round {r_idx} API call failed: {exc}")
                return

            extracted_code = extract_python_code(res.raw_response, entry_point=entry_point)
            ev = evaluate_solution(extracted_code, task["test"], timeout=args.eval_timeout)

            passed = int(ev["passed"])
            diag = compute_ci_diagnostics(
                passed=passed,
                status=str(ev["status"]),
                raw_error=str(ev.get("error", "")),
                tests_run=int(ev.get("tests_run", 0)),
                num_failures=int(ev.get("num_failures", 0)),
                num_errors=int(ev.get("num_errors", 0)),
                max_trace_chars=args.max_trace_chars,
            )
            prog = compute_progress_features(
                prev_rec=history[-1],
                curr_diag=diag,
                curr_passed=passed,
                curr_code=extracted_code,
                source_code=str(base_rec.get("extracted_code", "")),
            )
            cost_usd = compute_usd_cost(config.alias, res.prompt_tokens, res.completion_tokens)

            rec = {
                "task_id": tid,
                "split": split,
                "model_tag": model_tag,
                "round_idx": r_idx,
                "round_model_alias": config.alias,
                "round_model_name": config.model_name,
                "round_thinking": config.thinking or "auto",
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
                "cost_usd": float(cost_usd),
                "latency_sec": float(res.latency_sec),
                "eval_sec": float(ev.get("eval_sec", 0.0)),
                "finish_reason": res.finish_reason,
                "extracted_code": extracted_code,
                "raw_error": str(ev.get("error", "")),
                **diag,
                **prog,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            _persist(rec)
            history.append(rec)

            with stats_lock:
                session_calls += 1
                session_passes += passed
                session_tokens += int(res.total_tokens)
                session_cost += cost_usd

            if passed == 1:
                return  # Immediate Early Exit!

    num_workers = max(1, args.workers)
    if num_workers == 1:
        for tid in tqdm(pending_task_ids, desc=f"Multi-round {split}/{model_tag}", unit="task"):
            _run_task_rounds(tid)
    else:
        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = {executor.submit(_run_task_rounds, tid): tid for tid in pending_task_ids}
            for fut in tqdm(
                as_completed(futures),
                total=len(futures),
                desc=f"Multi-round {split}/{model_tag}",
                unit="task",
            ):
                fut.result()

    print(
        f"\n[11_multiround] Session complete! Live API calls={session_calls} | "
        f"New passes={session_passes} | Tokens={session_tokens:,} | "
        f"Cost=${session_cost:.4f} | Errors={session_errors}"
    )
    _print_trajectory_summary(split, model_tag, all_task_ids, existing, args.max_rounds)


def _print_trajectory_summary(
    split: str,
    model_tag: str,
    all_task_ids: list[str],
    existing: dict[tuple[str, int], dict[str, Any]],
    max_rounds: int,
) -> None:
    present_ids = [tid for tid in all_task_ids if (tid, 0) in existing]
    n = len(present_ids)
    if n == 0:
        return
    print(f"[11_multiround] Cumulative Pass@1 curve ({split}/{model_tag}, n={n}):")
    for r in range(max_rounds + 1):
        passed_by_r = 0
        calls_at_r = 0
        for tid in present_ids:
            if any(
                int(existing[(tid, k)]["passed"]) == 1
                for k in range(r + 1)
                if (tid, k) in existing
            ):
                passed_by_r += 1
            if r > 0 and (tid, r) in existing:
                calls_at_r += 1
        extra = f" (calls at r={r}: {calls_at_r})" if r > 0 else ""
        print(f"  r={r}: {passed_by_r}/{n} ({100.0 * passed_by_r / n:.2f}%){extra}")


# ==============================================================================
# Export Mode: Build dataset_multiround_{split}.csv & steps_multiround_{split}.csv
# ==============================================================================


def run_export_mode(args: argparse.Namespace) -> None:
    """Export task-level wide table and round-level decision step table."""
    split = args.split
    paths = get_split_paths(split)
    out_dir = paths["out_dir"]
    assert out_dir is not None
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = load_split_tasks(split)
    ordered_ids = [t["task_id"] for t in tasks]

    # Load static features from Phase 3/4 dataset CSV (read-only, only for feature ablation)
    static_df = pd.read_csv(paths["static_csv"])
    static_map = static_df.set_index("task_id").to_dict(orient="index")

    models_to_export = ["qwen", "deepseek"]
    if (out_dir / "trajectories_deepseek_thinklow.jsonl").exists():
        models_to_export.append("deepseek_thinklow")

    traj_by_model: dict[str, dict[tuple[str, int], dict[str, Any]]] = {}
    for m in models_to_export:
        p = out_dir / f"trajectories_{m}.jsonl"
        if not p.exists():
            raise FileNotFoundError(f"Missing required trajectory file: {p}")
        traj_by_model[m] = load_trajectory_index(p)

    max_rounds = args.max_rounds
    task_rows: list[dict[str, Any]] = []
    step_rows: list[dict[str, Any]] = []

    q_idx = traj_by_model["qwen"]
    d_idx = traj_by_model["deepseek"]

    for tid in ordered_ids:
        if (tid, 0) not in q_idx or (tid, 0) not in d_idx:
            continue
        r0 = q_idx[(tid, 0)]
        r0_pass = int(r0["passed"])
        st = static_map.get(tid, {})

        row: dict[str, Any] = {
            "task_id": tid,
            "split": split,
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
            row[scol] = float(st.get(scol, 0.0))

        # Populate per-model per-round and trajectory summary columns
        for m in models_to_export:
            idx = traj_by_model[m]
            cum_pass = r0_pass
            pass_round = 0 if r0_pass == 1 else -1
            rounds_used = 0
            tot_tok = tot_ptok = tot_ctok = 0
            tot_usd = tot_lat = tot_ev = 0.0

            for r in range(1, max_rounds + 1):
                rec = idx.get((tid, r))
                if rec is not None and r0_pass == 0:
                    called = 1
                    r_pass = int(rec["passed"])
                    if r_pass == 1 and cum_pass == 0:
                        pass_round = r
                    cum_pass = max(cum_pass, r_pass)
                    rounds_used += 1
                    pt = int(rec["prompt_tokens"])
                    ct = int(rec["completion_tokens"])
                    tt = int(rec["total_tokens"])
                    cu = float(rec["cost_usd"])
                    la = float(rec["latency_sec"])
                    es = float(rec["eval_sec"])
                    tot_ptok += pt
                    tot_ctok += ct
                    tot_tok += tt
                    tot_usd += cu
                    tot_lat += la
                    tot_ev += es

                    row[f"{m}_r{r}_called"] = called
                    row[f"{m}_r{r}_pass"] = r_pass
                    row[f"{m}_r{r}_cum_pass"] = cum_pass
                    row[f"{m}_r{r}_prompt_tokens"] = pt
                    row[f"{m}_r{r}_completion_tokens"] = ct
                    row[f"{m}_r{r}_tokens"] = tt
                    row[f"{m}_r{r}_cost_usd"] = cu
                    row[f"{m}_r{r}_latency_sec"] = la
                    row[f"{m}_r{r}_eval_sec"] = es
                    row[f"{m}_r{r}_failed_tests"] = int(rec["failed_tests_count"])
                    row[f"{m}_r{r}_tests_run"] = int(rec["tests_run"])
                    row[f"{m}_r{r}_fail_ratio"] = float(rec["fail_ratio"])
                    row[f"{m}_r{r}_error_category"] = rec["error_category"]
                    row[f"{m}_r{r}_progress_state"] = rec["progress_state"]
                    row[f"{m}_r{r}_stagnation_rounds"] = int(rec["stagnation_rounds"])
                    row[f"{m}_r{r}_error_transition"] = rec["error_transition"]
                    row[f"{m}_r{r}_delta_failed_tests"] = int(rec["delta_failed_tests"])
                    row[f"{m}_r{r}_code_changed"] = int(rec["code_changed"])
                else:
                    row[f"{m}_r{r}_called"] = 0
                    row[f"{m}_r{r}_pass"] = cum_pass
                    row[f"{m}_r{r}_cum_pass"] = cum_pass
                    row[f"{m}_r{r}_prompt_tokens"] = 0
                    row[f"{m}_r{r}_completion_tokens"] = 0
                    row[f"{m}_r{r}_tokens"] = 0
                    row[f"{m}_r{r}_cost_usd"] = 0.0
                    row[f"{m}_r{r}_latency_sec"] = 0.0
                    row[f"{m}_r{r}_eval_sec"] = 0.0
                    row[f"{m}_r{r}_failed_tests"] = 0
                    row[f"{m}_r{r}_tests_run"] = int(r0["tests_run"])
                    row[f"{m}_r{r}_fail_ratio"] = 0.0
                    row[f"{m}_r{r}_error_category"] = "Passed" if cum_pass == 1 else "Skipped"
                    row[f"{m}_r{r}_progress_state"] = "same"
                    row[f"{m}_r{r}_stagnation_rounds"] = 0
                    row[f"{m}_r{r}_error_transition"] = "Pass->Pass" if cum_pass == 1 else "Skip"
                    row[f"{m}_r{r}_delta_failed_tests"] = 0
                    row[f"{m}_r{r}_code_changed"] = 0

            row[f"{m}_final_pass"] = cum_pass
            row[f"{m}_repaired"] = int(r0_pass == 0 and cum_pass == 1)
            row[f"{m}_pass_round"] = pass_round
            row[f"{m}_rounds_used"] = rounds_used
            row[f"{m}_total_repair_prompt_tokens"] = tot_ptok
            row[f"{m}_total_repair_completion_tokens"] = tot_ctok
            row[f"{m}_total_repair_tokens"] = tot_tok
            row[f"{m}_total_repair_cost_usd"] = tot_usd
            row[f"{m}_total_repair_latency_sec"] = tot_lat
            row[f"{m}_total_repair_eval_sec"] = tot_ev

        # Task-level Table 7 Regret & Oracle labels across T_max=4
        q_rep = int(row["qwen_repaired"])
        d_rep = int(row["deepseek_repaired"])
        row["y_small_pass_t4"] = q_rep
        row["y_large_pass_t4"] = d_rep
        row["y_regret_t4"] = int(r0_pass == 0 and q_rep == 0 and d_rep == 1)
        row["is_dual_fail_t4"] = int(r0_pass == 0 and q_rep == 0 and d_rep == 0)
        row["is_both_pass_t4"] = int(r0_pass == 0 and q_rep == 1 and d_rep == 1)
        row["is_qwen_only_t4"] = int(r0_pass == 0 and q_rep == 1 and d_rep == 0)
        row["union_pass_t4"] = int(r0_pass == 1 or q_rep == 1 or d_rep == 1)
        task_rows.append(row)

        # Build strictly pre-decision step rows for failed C0 tasks (r = 1..max_rounds)
        if r0_pass == 0:
            for r in range(1, max_rounds + 1):
                prev_q = q_idx.get((tid, r - 1))
                curr_q = q_idx.get((tid, r))
                if prev_q is None or curr_q is None:
                    break  # Qwen already exited early before round r
                if int(prev_q["passed"]) == 1:
                    break

                # Pre-decision features are strictly observed at the END of round r - 1
                q_pass_r = int(curr_q["passed"])
                q_pass_rem = int(
                    any(
                        int(q_idx[(tid, k)]["passed"]) == 1
                        for k in range(r, max_rounds + 1)
                        if (tid, k) in q_idx
                    )
                )
                d_curr = d_idx.get((tid, r))
                d_pass_r = int(d_curr["passed"]) if d_curr is not None else int(row["deepseek_repaired"])
                d_pass_rem = int(row["deepseek_repaired"])

                # Cost of remaining trajectory if routed to Qwen vs DeepSeek from round r
                q_rem_cost = sum(
                    float(q_idx[(tid, k)]["cost_usd"])
                    for k in range(r, max_rounds + 1)
                    if (tid, k) in q_idx
                )
                # Remaining DeepSeek calls if escalating at step r (using up to max_rounds - r + 1 rounds)
                rem_budget = max_rounds - r + 1
                d_rem_cost = sum(
                    float(d_idx[(tid, k)]["cost_usd"])
                    for k in range(1, rem_budget + 1)
                    if (tid, k) in d_idx
                )

                step_rec: dict[str, Any] = {
                    "task_id": tid,
                    "split": split,
                    "round_idx": r,
                    # Strictly pre-decision CI diagnostics (from round r-1)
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
                    # Strictly pre-decision cross-round progress features (observed after round r-1)
                    "prev_failed_tests_count": int(prev_q["prev_failed_tests_count"]),
                    "delta_failed_tests": int(prev_q["delta_failed_tests"]),
                    "progress_state": prev_q["progress_state"],
                    "stagnation_rounds": int(prev_q["stagnation_rounds"]),
                    "error_transition": prev_q["error_transition"],
                    "code_changed": int(prev_q["code_changed"]),
                    # Static features (strictly reserved for static-feature ablation)
                    **{scol: float(st.get(scol, 0.0)) for scol in STATIC_FEATURE_COLS},
                    # Outcomes & labels for round r / remaining horizon
                    "qwen_pass_r": q_pass_r,
                    "qwen_pass_remaining": q_pass_rem,
                    "deepseek_pass_r": d_pass_r,
                    "deepseek_pass_remaining": d_pass_rem,
                    "qwen_cost_r": float(curr_q["cost_usd"]),
                    "qwen_tokens_r": int(curr_q["total_tokens"]),
                    "qwen_latency_r": float(curr_q["latency_sec"]) + float(curr_q["eval_sec"]),
                    "qwen_rem_cost_usd": q_rem_cost,
                    "deepseek_rem_cost_usd": d_rem_cost,
                    "y_small_pass_step": q_pass_rem,
                    "y_regret_step": int(q_pass_rem == 0 and d_pass_rem == 1),
                    "y_dual_fail_step": int(q_pass_rem == 0 and d_pass_rem == 0),
                    "y_small_pass_round": q_pass_r,
                    "y_regret_round": int(q_pass_r == 0 and d_pass_r == 1),
                }
                step_rows.append(step_rec)

    ds_df = pd.DataFrame(task_rows)
    st_df = pd.DataFrame(step_rows)

    ds_path = out_dir / f"dataset_multiround_{split}.csv"
    st_path = out_dir / f"steps_multiround_{split}.csv"
    ds_df.to_csv(ds_path, index=False, encoding="utf-8-sig")
    st_df.to_csv(st_path, index=False, encoding="utf-8-sig")

    n_all = len(ds_df)
    n_fail = int(ds_df["needs_repair"].sum())
    c0_p = int(ds_df["r0_pass"].sum())
    q_p = int(ds_df["qwen_final_pass"].sum())
    d_p = int(ds_df["deepseek_final_pass"].sum())
    reg_cnt = int(ds_df["y_regret_t4"].sum())
    df_cnt = int(ds_df["is_dual_fail_t4"].sum())
    print(
        f"[11_multiround] Exported {split}:\n"
        f"  Task table: {ds_path} (n={n_all}, failed_C0={n_fail})\n"
        f"  Step table: {st_path} (rows={len(st_df)})\n"
        f"  Pass@1 (T={max_rounds}): C0={c0_p}/{n_all} ({100*c0_p/n_all:.2f}%) | "
        f"Always-Qwen={q_p}/{n_all} ({100*q_p/n_all:.2f}%) | "
        f"Always-DS={d_p}/{n_all} ({100*d_p/n_all:.2f}%) | "
        f"Gap={100*(d_p-q_p)/n_all:+.2f} pp\n"
        f"  T={max_rounds} breakdown on failed C0: Regret(SmallFail∧LargePass)={reg_cnt}, "
        f"Dual-Fail={df_cnt}, Both-Pass={int(ds_df['is_both_pass_t4'].sum())}, "
        f"Qwen-Only={int(ds_df['is_qwen_only_t4'].sum())}"
    )


# ==============================================================================
# Live End-to-End Hybrid Routed Mode (--mode live-routed)
# ==============================================================================


def _extract_feature_vector(state_rec: dict[str, Any], round_idx: int, feature_names: list[str]) -> np.ndarray:
    """Build exact feature vector matching Stage 12 router artifact specification."""
    prog = str(state_rec.get("progress_state", "same"))
    trans = str(state_rec.get("error_transition", "Init->RT"))
    cat = str(state_rec.get("error_category", "OtherRuntime"))

    feat_map: dict[str, float] = {
        "round_idx": float(round_idx),
        "error_is_assertion": float(state_rec.get("error_is_assertion", 0)),
        "error_is_runtime": float(state_rec.get("error_is_runtime", 0)),
        "error_is_timeout_or_import": float(state_rec.get("error_is_timeout_or_import", 0)),
        "is_import_err": float(cat == "ImportError"),
        "is_type_err": float(cat == "TypeError"),
        "failed_tests_count": float(math.log1p(max(0.0, float(state_rec.get("failed_tests_count", 1))))),
        "tests_run": float(math.log1p(max(0.0, float(state_rec.get("tests_run", 0))))),
        "fail_ratio": float(state_rec.get("fail_ratio", 1.0)),
        "raw_error_len": float(math.log1p(max(0.0, float(state_rec.get("raw_error_len", 0))))),
        "traceback_depth": float(math.log1p(max(0.0, float(state_rec.get("traceback_depth", 0))))),
        "has_task_func_frame": float(state_rec.get("has_task_func_frame", 0)),
        "prev_failed_tests_count": float(
            math.log1p(max(0.0, float(state_rec.get("prev_failed_tests_count", 1))))
        ),
        "delta_failed_tests": float(state_rec.get("delta_failed_tests", 0)),
        "stagnation_rounds": float(state_rec.get("stagnation_rounds", 0)),
        "code_changed": float(state_rec.get("code_changed", 0)),
        "progress_better": float(prog == "better"),
        "progress_same": float(prog == "same"),
        "progress_worse": float(prog == "worse"),
        "trans_rt_to_assert": float(trans == "RT->Assert"),
        "trans_assert_to_assert": float(trans == "Assert->Assert"),
        "trans_rt_to_rt": float(trans == "RT->RT"),
        "trans_assert_to_rt": float(trans == "Assert->RT"),
    }
    for c in ERROR_CATEGORIES:
        feat_map[f"cat_{c}"] = float(cat == c)

    return np.array([feat_map.get(name, 0.0) for name in feature_names], dtype=float)


def _predict_tree_proba(tree_dict: dict[str, Any], x: np.ndarray) -> float:
    """Evaluate a serialized binary decision tree node dict and return P(y=1)."""
    node = tree_dict
    while not node.get("is_leaf", False):
        f_idx = int(node["feature"])
        thr = float(node["threshold"])
        if x[f_idx] <= thr:
            node = node["left"]
        else:
            node = node["right"]
    return float(node["prob_pos"])


def predict_router_proba(artifact: dict[str, Any], state_rec: dict[str, Any], round_idx: int) -> float:
    """Predict P(Regret = Small Fail ∧ Large Pass) from a JSON router artifact."""
    model_type = artifact["model_type"]
    feat_names = artifact["feature_names"]
    x = _extract_feature_vector(state_rec, round_idx, feat_names)

    if model_type == "lr":
        mean = np.array(artifact["scaler_mean"], dtype=float)
        scale = np.array(artifact["scaler_scale"], dtype=float)
        scale = np.where(scale == 0.0, 1.0, scale)
        x_s = (x - mean) / scale
        coef = np.array(artifact["coef"], dtype=float)
        intercept = float(artifact["intercept"])
        logit = float(np.dot(x_s, coef) + intercept)
        logit = max(-30.0, min(30.0, logit))
        return 1.0 / (1.0 + math.exp(-logit))
    if model_type == "dt":
        return _predict_tree_proba(artifact["tree"], x)
    if model_type == "rf":
        trees = artifact["trees"]
        return float(np.mean([_predict_tree_proba(t, x) for t in trees]))
    if model_type == "zeroshot_rule":
        if round_idx == 1:
            return 1.0 if int(state_rec.get("error_is_assertion", 0)) == 1 else 0.0
        stag = int(state_rec.get("stagnation_rounds", 0))
        is_assert = int(state_rec.get("error_is_assertion", 0))
        return 1.0 if (stag >= 1 or is_assert == 1) else 0.0
    raise ValueError(f"Unsupported router model_type: {model_type}")


def run_live_routed_mode(args: argparse.Namespace) -> None:
    """Execute real end-to-end hybrid multi-round repair on Holdout-200 using a router artifact."""
    if args.router_artifact is None or not args.router_artifact.exists():
        raise FileNotFoundError(
            f"--router-artifact must point to an existing JSON file (got: {args.router_artifact})."
        )

    artifact = json.loads(args.router_artifact.read_text(encoding="utf-8"))
    split = args.split
    paths = get_split_paths(split)
    out_dir = paths["out_dir"]
    assert out_dir is not None
    out_dir.mkdir(parents=True, exist_ok=True)

    route_tag = sanitize_model_tag(args.model_tag or artifact.get("artifact_name", "live_routed"))
    out_path = args.output or (out_dir / f"live_routed_{route_tag}.jsonl")

    qwen_cfg = load_model_config("qwen", thinking="disabled")
    ds_cfg = load_model_config("deepseek", thinking="disabled")

    tasks = load_split_tasks(split)
    task_map = {t["task_id"]: t for t in tasks}
    raw_c0_map = {
        str(r["task_id"]): r
        for r in load_jsonl(paths["raw_c0"])
        if r.get("task_id") and (r.get("extracted_code") or "").strip()
    }
    eval_c0_map = {
        str(r["task_id"]): r
        for r in load_jsonl(paths["eval_c0"])
        if r.get("task_id") and "r0_pass" in r
    }
    r0_diag_map: dict[str, dict[str, Any]] = {}
    if paths["r0_diag"] is not None and paths["r0_diag"].exists():
        r0_diag_map = {
            str(r["task_id"]): r for r in load_jsonl(paths["r0_diag"]) if r.get("task_id")
        }

    # Optionally reuse deterministic R1 if exact same C0 input is passed to qwen/deepseek at r=1
    r1_cache: dict[str, dict[str, dict[str, Any]]] = {"qwen": {}, "deepseek": {}}
    if args.bootstrap_r1:
        for m in ("qwen", "deepseek"):
            tpath = out_dir / f"trajectories_{m}.jsonl"
            if tpath.exists():
                idx = load_trajectory_index(tpath)
                for (tid, r_i), rec in idx.items():
                    if r_i == 1:
                        r1_cache[m][tid] = rec

    existing = load_trajectory_index(out_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(out_path, rec)
            existing[key] = rec

    all_task_ids = [
        t["task_id"] for t in tasks if t["task_id"] in raw_c0_map and t["task_id"] in eval_c0_map
    ]
    failed_ids = [tid for tid in all_task_ids if int(eval_c0_map[tid]["r0_pass"]) == 0]
    if args.limit is not None:
        target_failed = failed_ids[: args.limit]
        target_all = target_failed
    else:
        target_failed = failed_ids
        target_all = all_task_ids

    for tid in target_all:
        if (tid, 0) not in existing:
            r0 = build_r0_record(
                split=split,
                model_tag=route_tag,
                task_id=tid,
                c0_rec=raw_c0_map[tid],
                ev0_rec=eval_c0_map[tid],
                r0_diag_rec=r0_diag_map.get(tid),
            )
            r0["router_prob"] = 0.0
            r0["router_action"] = "c0"
            _persist(r0)

    policy_mode = str(artifact.get("policy_mode", "regret_gated_cascade"))
    tau_escalate = float(artifact.get("tau_escalate", 0.35))
    tau_stop = float(artifact.get("tau_stop", 0.15))
    max_rounds = int(artifact.get("max_rounds", args.max_rounds))
    qwen_probe_rounds = int(artifact.get("qwen_probe_rounds", 1))

    print(
        f"[11_live_routed] Split={split} | Policy={policy_mode} ({artifact.get('model_type')}) | "
        f"tau_escalate={tau_escalate:.3f} | tau_stop={tau_stop:.3f} | MaxRounds={max_rounds}\n"
        f"[11_live_routed] Target failed tasks={len(target_failed)} | Output={out_path}"
    )

    def _task_finished(tid: str) -> bool:
        for r_i in range(max_rounds + 1):
            rec = existing.get((tid, r_i))
            if rec is None:
                return False
            if int(rec["passed"]) == 1 or rec.get("router_action") == "early_stop_dualfail":
                return True
        return True

    pending = [tid for tid in target_failed if not _task_finished(tid)]
    print(f"[11_live_routed] Already completed: {len(target_failed) - len(pending)} | Pending: {len(pending)}")

    if not pending:
        _print_trajectory_summary(split, route_tag, target_all, existing, max_rounds)
        return

    def _run_live_one(tid: str) -> None:
        task = task_map[tid]
        entry_point = task.get("entry_point", "task_func")
        q_client = create_openai_client(qwen_cfg, timeout=args.timeout)
        d_client = create_openai_client(ds_cfg, timeout=args.timeout)

        history: list[dict[str, Any]] = [existing[(tid, 0)]]
        if int(history[0]["passed"]) == 1:
            return

        escalated_to_ds = False
        for r_idx in range(1, max_rounds + 1):
            prev_done = existing.get((tid, r_idx))
            if prev_done is not None:
                history.append(prev_done)
                if prev_done.get("round_model_alias") == "deepseek":
                    escalated_to_ds = True
                if int(prev_done["passed"]) == 1 or prev_done.get("router_action") == "early_stop_dualfail":
                    return
                continue

            prev_state = history[-1]
            p_regret = predict_router_proba(artifact, prev_state, r_idx)

            # Decide action for round r_idx
            if policy_mode == "regret_gated_cascade":
                if r_idx <= qwen_probe_rounds and not escalated_to_ds:
                    chosen_model = "qwen"
                    action = "qwen_probe"
                elif escalated_to_ds:
                    chosen_model = "deepseek"
                    action = "deepseek_continue"
                else:
                    # After Qwen probe failed, Regret router gates escalation vs dead-task early stop
                    if p_regret >= tau_escalate:
                        chosen_model = "deepseek"
                        action = "escalate_deepseek"
                        escalated_to_ds = True
                    elif p_regret < tau_stop:
                        # Intercept dual-fail dead task! Zero API cost!
                        stop_rec = {
                            "task_id": tid,
                            "split": split,
                            "model_tag": route_tag,
                            "round_idx": r_idx,
                            "round_model_alias": "none",
                            "round_model_name": "early_stop",
                            "round_thinking": "none",
                            "is_bootstrapped": False,
                            "reverted_to_best": False,
                            "source_round_idx": int(prev_state["round_idx"]),
                            "passed": 0,
                            "status": "early_stop_dualfail",
                            "early_exit": True,
                            "prompt_tokens": 0,
                            "completion_tokens": 0,
                            "reasoning_tokens": 0,
                            "total_tokens": 0,
                            "cost_usd": 0.0,
                            "latency_sec": 0.0,
                            "eval_sec": 0.0,
                            "finish_reason": "early_stop",
                            "extracted_code": str(prev_state.get("extracted_code", "")),
                            "raw_error": str(prev_state.get("raw_error", "")),
                            "error_category": prev_state["error_category"],
                            "exception_type": prev_state["exception_type"],
                            "failed_test_name": prev_state["failed_test_name"],
                            "cleaned_traceback": prev_state["cleaned_traceback"],
                            "raw_error_len": int(prev_state["raw_error_len"]),
                            "cleaned_trace_len": int(prev_state["cleaned_trace_len"]),
                            "traceback_lines": int(prev_state["traceback_lines"]),
                            "traceback_depth": int(prev_state["traceback_depth"]),
                            "has_task_func_frame": int(prev_state["has_task_func_frame"]),
                            "error_is_assertion": int(prev_state["error_is_assertion"]),
                            "error_is_runtime": int(prev_state["error_is_runtime"]),
                            "error_is_timeout_or_import": int(prev_state["error_is_timeout_or_import"]),
                            "tests_run": int(prev_state["tests_run"]),
                            "num_failures": int(prev_state["num_failures"]),
                            "num_errors": int(prev_state["num_errors"]),
                            "failed_tests_count": int(prev_state["failed_tests_count"]),
                            "fail_ratio": float(prev_state["fail_ratio"]),
                            "prev_failed_tests_count": int(prev_state["failed_tests_count"]),
                            "delta_failed_tests": 0,
                            "progress_state": "same",
                            "stagnation_rounds": int(prev_state["stagnation_rounds"]) + 1,
                            "error_transition": prev_state["error_transition"],
                            "code_changed": 0,
                            "router_prob": float(p_regret),
                            "router_action": "early_stop_dualfail",
                            "timestamp": datetime.now(UTC).isoformat(),
                        }
                        _persist(stop_rec)
                        return
                    else:
                        chosen_model = "qwen"
                        action = "qwen_continue"
            else:
                # Pure multi-round regret routing (escalate permanently once triggered)
                if escalated_to_ds or p_regret >= tau_escalate:
                    chosen_model = "deepseek"
                    action = "deepseek_routed" if not escalated_to_ds else "deepseek_continue"
                    escalated_to_ds = True
                else:
                    chosen_model = "qwen"
                    action = "qwen_routed"

            # Optional R1 reuse ONLY when r_idx == 1 (exact identical C0 input, temp=0)
            if r_idx == 1 and args.bootstrap_r1 and tid in r1_cache[chosen_model]:
                cached = dict(r1_cache[chosen_model][tid])
                cached["model_tag"] = route_tag
                cached["router_prob"] = float(p_regret)
                cached["router_action"] = action
                _persist(cached)
                history.append(cached)
                if int(cached["passed"]) == 1:
                    return
                continue

            cfg = qwen_cfg if chosen_model == "qwen" else ds_cfg
            cli = q_client if chosen_model == "qwen" else d_client
            messages, base_rec, reverted = build_multiround_repair_messages(
                instruct_prompt=task["instruct_prompt"],
                history=history,
                next_round_idx=r_idx,
                max_trace_chars=args.max_trace_chars,
            )
            res = call_chat_completion(
                client=cli,
                model_name=cfg.model_name,
                messages=messages,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                thinking=cfg.thinking,
            )
            extracted_code = extract_python_code(res.raw_response, entry_point=entry_point)
            ev = evaluate_solution(extracted_code, task["test"], timeout=args.eval_timeout)
            passed = int(ev["passed"])
            diag = compute_ci_diagnostics(
                passed=passed,
                status=str(ev["status"]),
                raw_error=str(ev.get("error", "")),
                tests_run=int(ev.get("tests_run", 0)),
                num_failures=int(ev.get("num_failures", 0)),
                num_errors=int(ev.get("num_errors", 0)),
                max_trace_chars=args.max_trace_chars,
            )
            prog = compute_progress_features(
                prev_rec=history[-1],
                curr_diag=diag,
                curr_passed=passed,
                curr_code=extracted_code,
                source_code=str(base_rec.get("extracted_code", "")),
            )
            cost_usd = compute_usd_cost(cfg.alias, res.prompt_tokens, res.completion_tokens)
            rec = {
                "task_id": tid,
                "split": split,
                "model_tag": route_tag,
                "round_idx": r_idx,
                "round_model_alias": cfg.alias,
                "round_model_name": cfg.model_name,
                "round_thinking": cfg.thinking or "auto",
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
                "cost_usd": float(cost_usd),
                "latency_sec": float(res.latency_sec),
                "eval_sec": float(ev.get("eval_sec", 0.0)),
                "finish_reason": res.finish_reason,
                "extracted_code": extracted_code,
                "raw_error": str(ev.get("error", "")),
                **diag,
                **prog,
                "router_prob": float(p_regret),
                "router_action": action,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            _persist(rec)
            history.append(rec)
            if passed == 1:
                return

    num_workers = max(1, args.workers)
    if num_workers == 1:
        for tid in tqdm(pending, desc=f"Live-Routed {split}", unit="task"):
            _run_live_one(tid)
    else:
        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = {executor.submit(_run_live_one, tid): tid for tid in pending}
            for fut in tqdm(as_completed(futures), total=len(futures), desc=f"Live-Routed {split}", unit="task"):
                fut.result()

    _print_trajectory_summary(split, route_tag, target_all, existing, max_rounds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 11 (Phase 5): Multi-Round Adaptive CI Repair Engine & Live Routed Executor."
    )
    parser.add_argument(
        "--mode",
        type=str,
        choices=["collect", "export", "live-routed"],
        default="collect",
        help="Execution mode: collect trajectories, export wide/step CSVs, or run live-routed validation.",
    )
    parser.add_argument(
        "--split",
        type=str,
        choices=["hard148", "holdout200"],
        required=True,
        help="Dataset split to operate on.",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="qwen",
        help="Repair model alias for --mode collect (e.g., qwen, deepseek).",
    )
    parser.add_argument(
        "--model-tag",
        type=str,
        default=None,
        help="Optional custom filename tag (default: model alias or {model}_think{thinking}).",
    )
    parser.add_argument(
        "--thinking",
        type=str,
        choices=["auto", "disabled", "low", "medium", "high", "max"],
        default=None,
        help="Native thinking mode control (e.g., disabled, low for deepseek_thinklow).",
    )
    parser.add_argument("--model-name", type=str, default=None, help="Override API model name.")
    parser.add_argument("--base-url", type=str, default=None, help="Override API base URL.")
    parser.add_argument("--api-key", type=str, default=None, help="Override API key.")
    parser.add_argument(
        "--max-rounds",
        type=int,
        default=4,
        help="Maximum repair rounds T_max (default: 4).",
    )
    parser.add_argument(
        "--bootstrap-r1",
        action="store_true",
        help="Losslessly import existing Phase 3/4 Round 1 repair & eval logs without API calls.",
    )
    parser.add_argument(
        "--bootstrap-only",
        action="store_true",
        help="Only materialize R0 and bootstrapped R1 records without making live API calls.",
    )
    parser.add_argument(
        "--router-artifact",
        type=Path,
        default=None,
        help="Path to Stage 12 router artifact JSON (required for --mode live-routed).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional custom output JSONL path.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit to first N failed tasks for smoke testing (e.g., --limit 5).",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature (default: 0.0).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=4096,
        help="Max completion tokens per repair call (default: 4096).",
    )
    parser.add_argument(
        "--max-trace-chars",
        type=int,
        default=1000,
        help="Max characters of cleaned traceback included in prompt (default: 1000).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Per-request HTTP timeout in seconds (default: 120.0).",
    )
    parser.add_argument(
        "--eval-timeout",
        type=float,
        default=20.0,
        help="Per-task sandbox unit-test timeout in seconds (default: 20.0).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=6,
        help="Number of concurrent worker threads (default: 6).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.mode == "collect":
        run_collect_mode(args)
    elif args.mode == "export":
        run_export_mode(args)
    elif args.mode == "live-routed":
        run_live_routed_mode(args)
    else:
        raise ValueError(f"Unknown mode: {args.mode}")


if __name__ == "__main__":
    main()
