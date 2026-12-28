# ruff: noqa: N999
"""Stage 14 (Phase 6): Reasoning-Tier Multi-Round CI Repair Collector & Live Routed Executor.

Upgrades the strong model from non-thinking mode (`deepseek-v4-pro`, `thinking=disabled`)
to reasoning mode (`deepseek-v4-pro`, `thinking=low`, with `--thinking medium` reserved),
creating a genuinely large capability gap and high API cost/latency ratio (~20:1-30:1 cost,
~15:1 latency) while 100% reusing existing Qwen and DeepSeek-NoThink trajectories read-only.

Strict Read-Only Isolation:
  - NEVER modifies any Phase 1-5 files (`src/01`-`src/13`, `data/raw_*`, `data/eval_*`,
    `data/dataset_*`, `data/holdout200/*`, `data/multiround/hard148/*`,
    `data/multiround/holdout200/*`, `data/multiround/qwen_c0_*/*`, existing `results/*`).
  - All new trajectories and exported tables are written exclusively under:
      - `data/multiround/thinklow_weak_start_{hard148,holdout200}/`
      - `data/multiround/thinklow_full_strong_{hard148,holdout200}/`
    (or `think{thinking}_*` when `--thinking medium`/`high` is used).

Modes:
  --mode collect-repair       Read existing failing weak-start Qwen C0 solutions and run
                              DeepSeek reasoning iterative repair (r=1..max_rounds, Early Exit,
                              rollback, checkpoint/resume by (task_id, round_idx)).
  --mode collect-full-strong  Generate + sandbox-eval DeepSeek reasoning Round 0 C0 and run
                              DeepSeek reasoning iterative repair (r=1..max_rounds) on failing C0
                              as the absolute Full-Strong Reasoning upper-bound control.
  --mode export               Merge read-only Qwen + DeepSeek-NoThink trajectories with new
                              DeepSeek-ThinkLow trajectories into 3-model aligned wide CSV
                              (`dataset_reasoning_{split}.csv`) and leak-free step CSV
                              (`steps_reasoning_{split}.csv`).
  --mode live-routed          Load a Stage 15 router artifact JSON (2-tier or 3-tier) and run
                              real end-to-end live hybrid multi-round handoffs on Holdout-200.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from tqdm import tqdm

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
    load_bigcodebench_hard,
    load_jsonl,
    load_model_config,
    sanitize_model_tag,
)

MULTIROUND_DATA_ROOT = DATA_DIR / "multiround"
THINKLOW_RESULTS_DIR = RESULTS_DIR / "multiround" / "thinklow_routing"

# Safe reasoning-model API defaults (verified against Phase 2 thinklow probe logs)
DEFAULT_REASONING_MAX_TOKENS = 16384
DEFAULT_NON_REASONING_MAX_TOKENS = 4096
DEFAULT_REASONING_TIMEOUT = 360.0
DEFAULT_NON_REASONING_TIMEOUT = 120.0
DEFAULT_EVAL_TIMEOUT = 20.0
DEFAULT_WORKERS = 4


def _load_stage_module(name: str, rel_path: str):
    path = PROJECT_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_S01 = _load_stage_module("stage01_generate_p6", "src/01_generate.py")
_S03 = _load_stage_module("stage03_evaluate_p6", "src/03_evaluate.py")
_S11 = _load_stage_module("stage11_multiround_p6", "src/11_multiround_repair.py")

build_generation_messages = _S01.build_generation_messages
evaluate_solution = _S03.evaluate_solution
compute_usd_cost = _S11.compute_usd_cost
compute_ci_diagnostics = _S11.compute_ci_diagnostics
compute_progress_features = _S11.compute_progress_features
build_multiround_repair_messages = _S11.build_multiround_repair_messages
load_trajectory_index = _S11.load_trajectory_index
predict_router_proba = _S11.predict_router_proba
STATIC_FEATURE_COLS = _S11.STATIC_FEATURE_COLS


def get_phase6_paths(split: str, thinking: str = "low") -> dict[str, Path]:
    """Return read-only Phase 1-5 paths and isolated Phase 6 output directories."""
    if split not in {"hard148", "holdout200"}:
        raise ValueError(f"Unsupported split '{split}'. Expected 'hard148' or 'holdout200'.")

    think_key = sanitize_model_tag(thinking)
    prefix = f"think{think_key}"

    if split == "hard148":
        tasks_path = DATA_DIR / "bigcodebench_hard.jsonl"
        static_csv = DATA_DIR / "dataset_qwen.csv"
    else:
        tasks_path = DATA_DIR / "holdout200" / "bigcodebench_holdout200.jsonl"
        static_csv = DATA_DIR / "holdout200" / "dataset_b2_holdout200.csv"

    qwen_c0_dir = MULTIROUND_DATA_ROOT / f"qwen_c0_{split}"
    nothink_fs_dir = MULTIROUND_DATA_ROOT / split

    return {
        "tasks": tasks_path,
        "static_csv": static_csv,
        # Strictly read-only Phase 5 trajectories
        "ro_qwen_traj": qwen_c0_dir / "trajectories_qwen.jsonl",
        "ro_ds_nothink_traj": qwen_c0_dir / "trajectories_deepseek.jsonl",
        "ro_nothink_fs_traj": nothink_fs_dir / "trajectories_deepseek.jsonl",
        # Isolated Phase 6 output directories
        "weak_start_dir": MULTIROUND_DATA_ROOT / f"{prefix}_weak_start_{split}",
        "full_strong_dir": MULTIROUND_DATA_ROOT / f"{prefix}_full_strong_{split}",
    }


def load_tasks(split: str) -> list[dict[str, Any]]:
    if split == "hard148":
        return load_bigcodebench_hard()
    paths = get_phase6_paths(split)
    return load_jsonl(paths["tasks"])


def _compute_reasoning_ratio(reasoning_tokens: int, completion_tokens: int) -> float:
    if completion_tokens <= 0:
        return 0.0
    return round(min(1.0, max(0.0, float(reasoning_tokens) / float(completion_tokens))), 4)


def _check_jsonl_duplicates(path: Path, key_fields: tuple[str, ...]) -> tuple[int, int]:
    """Return (total_lines, duplicate_key_count) for integrity verification."""
    records = load_jsonl(path)
    seen: set[tuple[Any, ...]] = set()
    dups = 0
    for rec in records:
        k = tuple(rec.get(f) for f in key_fields)
        if k in seen:
            dups += 1
        else:
            seen.add(k)
    return len(records), dups


def _clone_r0_record(
    src_r0: dict[str, Any],
    split_tag: str,
    model_tag: str,
) -> dict[str, Any]:
    """Create a clean Round 0 trajectory record cloned from read-only Qwen C0 trajectory."""
    p_tok = int(src_r0.get("prompt_tokens", 0))
    c_tok = int(src_r0.get("completion_tokens", 0))
    r_tok = int(src_r0.get("reasoning_tokens", 0))
    rec = dict(src_r0)
    rec["split"] = split_tag
    rec["model_tag"] = model_tag
    rec["round_idx"] = 0
    rec["is_bootstrapped"] = True
    rec["reasoning_tokens"] = r_tok
    rec["reasoning_ratio"] = _compute_reasoning_ratio(r_tok, c_tok)
    rec["reasoning_chars"] = int(src_r0.get("reasoning_chars", 0))
    rec["prompt_tokens"] = p_tok
    rec["completion_tokens"] = c_tok
    rec["total_tokens"] = int(src_r0.get("total_tokens", p_tok + c_tok))
    rec["cost_usd"] = float(src_r0.get("cost_usd", compute_usd_cost("qwen", p_tok, c_tok)))
    return rec


def _print_reasoning_summary(
    label: str,
    traj_path: Path,
    target_ids: list[str],
    existing: dict[tuple[str, int], dict[str, Any]],
    max_rounds: int,
    include_c0_in_api_stats: bool = False,
) -> dict[str, float]:
    """Print detailed Pass@1, truncation, reasoning-token, latency, cost, and duplicate checks."""
    total_lines, dup_cnt = _check_jsonl_duplicates(traj_path, ("task_id", "round_idx"))

    n_target = len(target_ids)
    pass_by_r = [0] * (max_rounds + 1)
    api_recs: list[dict[str, Any]] = []
    repair_recs: list[dict[str, Any]] = []
    c0_recs: list[dict[str, Any]] = []

    for tid in target_ids:
        solved = 0
        for r_idx in range(max_rounds + 1):
            rec = existing.get((tid, r_idx))
            if rec is not None:
                if int(rec.get("passed", 0)) == 1:
                    solved = 1
                if r_idx == 0:
                    c0_recs.append(rec)
                    if include_c0_in_api_stats and not rec.get("is_bootstrapped", False):
                        api_recs.append(rec)
                else:
                    repair_recs.append(rec)
                    if not rec.get("is_bootstrapped", False):
                        api_recs.append(rec)
            pass_by_r[r_idx] += solved

    stats_recs = api_recs if api_recs else repair_recs
    n_calls = len(stats_recs)
    len_trunc = sum(1 for r in stats_recs if str(r.get("finish_reason", "")) == "length")
    trunc_pct = 100.0 * len_trunc / max(1, n_calls)

    avg_ptok = sum(int(r.get("prompt_tokens", 0)) for r in stats_recs) / max(1, n_calls)
    avg_ctok = sum(int(r.get("completion_tokens", 0)) for r in stats_recs) / max(1, n_calls)
    avg_rtok = sum(int(r.get("reasoning_tokens", 0)) for r in stats_recs) / max(1, n_calls)
    avg_rrat = sum(float(r.get("reasoning_ratio", 0.0)) for r in stats_recs) / max(1, n_calls)
    avg_usd = sum(float(r.get("cost_usd", 0.0)) for r in stats_recs) / max(1, n_calls)
    tot_usd = sum(float(r.get("cost_usd", 0.0)) for r in stats_recs)
    avg_lat = sum(float(r.get("latency_sec", 0.0)) for r in stats_recs) / max(1, n_calls)
    max_lat = max((float(r.get("latency_sec", 0.0)) for r in stats_recs), default=0.0)
    avg_eval = sum(float(r.get("eval_sec", 0.0)) for r in stats_recs) / max(1, n_calls)

    # Compute average repair rounds per failed C0 task in target_ids
    failed_in_target = [
        tid for tid in target_ids if (tid, 0) in existing and int(existing[(tid, 0)]["passed"]) == 0
    ]
    n_failed = len(failed_in_target)
    repair_calls_on_failed = sum(
        1 for tid in failed_in_target for r in range(1, max_rounds + 1) if (tid, r) in existing
    )
    avg_rounds_per_fail = repair_calls_on_failed / max(1, n_failed)
    avg_usd_per_fail = (
        sum(
            float(existing[(tid, r)].get("cost_usd", 0.0))
            for tid in failed_in_target
            for r in range(1, max_rounds + 1)
            if (tid, r) in existing
        )
        / max(1, n_failed)
    )
    repaired_cnt = sum(
        1
        for tid in failed_in_target
        if any(
            int(existing[(tid, r)].get("passed", 0)) == 1
            for r in range(1, max_rounds + 1)
            if (tid, r) in existing
        )
    )

    curve_str = " | ".join(
        f"R{r}: {pass_by_r[r]}/{n_target} ({100.0 * pass_by_r[r] / max(1, n_target):.1f}%)"
        for r in range(max_rounds + 1)
    )

    print(
        f"\n================ [{label}] Reasoning Trajectory Diagnostics ================\n"
        f"  File            : {traj_path} (lines={total_lines}, duplicates={dup_cnt})\n"
        f"  Pass@1 Curve    : {curve_str}\n"
        f"  Failed C0 Fixed : {repaired_cnt}/{n_failed} "
        f"({100.0 * repaired_cnt / max(1, n_failed):.1f}%) | "
        f"Avg rounds/failed-task = {avg_rounds_per_fail:.2f}\n"
        f"  API Calls       : {n_calls} | finish_reason=length: {len_trunc}/{n_calls} ({trunc_pct:.2f}%)\n"
        f"  Tokens/Call     : prompt={avg_ptok:.1f} | completion={avg_ctok:.1f} | "
        f"reasoning={avg_rtok:.1f} (ratio={100.0 * avg_rrat:.1f}%)\n"
        f"  Cost & Latency  : avg=${avg_usd:.5f}/call (${avg_usd_per_fail:.5f}/failed-task), "
        f"total=${tot_usd:.4f} | latency avg={avg_lat:.1f}s (max={max_lat:.1f}s), eval={avg_eval:.2f}s\n"
        f"============================================================================"
    )

    return {
        "n_calls": float(n_calls),
        "trunc_pct": trunc_pct,
        "avg_ptok": avg_ptok,
        "avg_ctok": avg_ctok,
        "avg_rtok": avg_rtok,
        "avg_rrat": avg_rrat,
        "avg_usd_per_call": avg_usd,
        "avg_usd_per_failed_task": avg_usd_per_fail,
        "avg_rounds_per_failed_task": avg_rounds_per_fail,
        "avg_lat_sec": avg_lat,
        "dup_cnt": float(dup_cnt),
    }


def _print_budget_projection(stats: dict[str, float], workers: int) -> None:
    """Estimate total API cost and wall-clock time for Stage B full collection."""
    usd_call = stats["avg_usd_per_call"]
    usd_fail = stats["avg_usd_per_failed_task"]
    rnd_fail = stats["avg_rounds_per_failed_task"]
    lat_call = stats["avg_lat_sec"]
    if usd_call <= 0 or rnd_fail <= 0:
        return

    # Weak-start repair: Hard-148 has 109 failed Qwen C0, Holdout-200 has 97 failed Qwen C0
    ws_hard_calls = 109 * rnd_fail
    ws_hold_calls = 97 * rnd_fail
    ws_hard_usd = 109 * usd_fail
    ws_hold_usd = 97 * usd_fail

    # Full-Strong C0 + Repair rough estimate:
    # Assume ThinkLow C0 solves ~40-50% on Hard-148 (~80 failed) and ~60-65% on Holdout-200 (~75 failed)
    # C0 cost per task is typically ~0.85x a repair call (shorter prompt, slightly shorter reasoning)
    c0_usd_est = usd_call * 0.85
    fs_hold_c0_calls = 200
    fs_hold_rep_calls = 75 * rnd_fail
    fs_hold_usd = fs_hold_c0_calls * c0_usd_est + 75 * usd_fail

    fs_hard_c0_calls = 148
    fs_hard_rep_calls = 82 * rnd_fail
    fs_hard_usd = fs_hard_c0_calls * c0_usd_est + 82 * usd_fail

    tot_calls = ws_hard_calls + ws_hold_calls + fs_hold_c0_calls + fs_hold_rep_calls + fs_hard_c0_calls + fs_hard_rep_calls
    tot_usd = ws_hard_usd + ws_hold_usd + fs_hold_usd + fs_hard_usd
    ws_only_usd = ws_hard_usd + ws_hold_usd

    w = max(1, workers)
    ws_hard_min = (ws_hard_calls * lat_call) / (60.0 * w)
    ws_hold_min = (ws_hold_calls * lat_call) / (60.0 * w)
    fs_hold_min = ((fs_hold_c0_calls + fs_hold_rep_calls) * lat_call) / (60.0 * w)
    fs_hard_min = ((fs_hard_c0_calls + fs_hard_rep_calls) * lat_call) / (60.0 * w)

    print(
        f"\n---------------- [Stage B Budget & Runtime Projection (workers={w})] ----------------\n"
        f"  1. Weak-Start Hard-148  (109 fail) : ~{ws_hard_calls:5.0f} calls | ~${ws_hard_usd:6.2f} | ~{ws_hard_min:5.1f} min\n"
        f"  2. Weak-Start Holdout   ( 97 fail) : ~{ws_hold_calls:5.0f} calls | ~${ws_hold_usd:6.2f} | ~{ws_hold_min:5.1f} min\n"
        f"     [Subtotal Weak-Start Both Splits]             | ~${ws_only_usd:6.2f} | ~{ws_hard_min + ws_hold_min:5.1f} min\n"
        f"  3. Full-Strong Holdout  (200 C0+R) : ~{fs_hold_c0_calls + fs_hold_rep_calls:5.0f} calls | ~${fs_hold_usd:6.2f} | ~{fs_hold_min:5.1f} min\n"
        f"  4. Full-Strong Hard-148 (148 C0+R) : ~{fs_hard_c0_calls + fs_hard_rep_calls:5.0f} calls | ~${fs_hard_usd:6.2f} | ~{fs_hard_min:5.1f} min\n"
        f"  TOTAL (All 4 Phases Combined)      : ~{tot_calls:5.0f} calls | ~${tot_usd:6.2f} | ~{(ws_hard_min + ws_hold_min + fs_hold_min + fs_hard_min):.1f} min\n"
        f"-------------------------------------------------------------------------------------\n"
    )


# ==============================================================================
# Mode 1.1: Weak-Start Reasoning Repair Trajectory Collection
# ==============================================================================


def run_collect_repair(args: argparse.Namespace) -> None:
    """Run DeepSeek reasoning repair (r=1..max_rounds) starting from read-only failing Qwen C0."""
    split = args.split
    thinking = args.thinking
    paths = get_phase6_paths(split, thinking=thinking)
    out_dir = paths["weak_start_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.max_tokens < 8192:
        print(
            f"[Warning] --max-tokens={args.max_tokens} is below 8192 for reasoning mode "
            f"(thinking={thinking}); recommended >= 16384 to avoid finish_reason=length truncation!"
        )

    config = load_model_config(
        model_alias=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
        model_name=args.model_name,
        thinking=thinking,
    )
    think_tag = sanitize_model_tag(thinking)
    model_tag = sanitize_model_tag(args.model_tag or f"{config.alias}_think{think_tag}")
    traj_path = args.output or (out_dir / f"trajectories_{model_tag}.jsonl")

    # Read-only load of existing Qwen C0 trajectories
    ro_qwen_path = paths["ro_qwen_traj"]
    if not ro_qwen_path.exists():
        raise FileNotFoundError(f"Missing read-only Qwen C0 trajectory: {ro_qwen_path}")
    ro_qwen_idx = load_trajectory_index(ro_qwen_path)

    tasks = load_tasks(split)
    task_map = {t["task_id"]: t for t in tasks}
    all_ids = [t["task_id"] for t in tasks if (t["task_id"], 0) in ro_qwen_idx]
    failed_ids = [tid for tid in all_ids if int(ro_qwen_idx[(tid, 0)]["passed"]) == 0]

    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("--limit must be a positive integer.")
        target_failed = failed_ids[: args.limit]
        summary_ids = target_failed
    else:
        target_failed = failed_ids
        summary_ids = all_ids

    existing = load_trajectory_index(traj_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(traj_path, rec)
            existing[key] = rec

    # Materialize Round 0 (zero API cost, cloned from read-only Qwen C0)
    split_tag = f"think{think_tag}_weak_start_{split}"
    r0_new = 0
    for tid in summary_ids:
        if (tid, 0) not in existing:
            r0_rec = _clone_r0_record(ro_qwen_idx[(tid, 0)], split_tag=split_tag, model_tag=model_tag)
            _persist(r0_rec)
            r0_new += 1

    def _needs_more(tid: str) -> bool:
        for r_i in range(args.max_rounds + 1):
            rec = existing.get((tid, r_i))
            if rec is None:
                return True
            if int(rec.get("passed", 0)) == 1:
                return False  # Early Exit already achieved
        return False

    pending = [tid for tid in target_failed if _needs_more(tid)]
    print(
        f"[14_reasoning] Mode=collect-repair | Split={split} | Model={config.model_name} "
        f"(thinking={config.thinking}) | max_tokens={args.max_tokens} | timeout={args.timeout}s\n"
        f"[14_reasoning] R0 cloned={r0_new} | Target failed C0={len(target_failed)} | "
        f"Already done={len(target_failed) - len(pending)} | Pending={len(pending)} | Workers={args.workers}\n"
        f"[14_reasoning] Output: {traj_path}"
    )

    stats_lock = threading.Lock()
    session_calls = 0
    session_passes = 0
    session_errors = 0
    session_cost = 0.0

    def _run_task(tid: str) -> None:
        nonlocal session_calls, session_passes, session_errors, session_cost
        task = task_map[tid]
        entry_point = task.get("entry_point", "task_func")
        client = create_openai_client(config, timeout=args.timeout)

        history: list[dict[str, Any]] = [existing[(tid, 0)]]
        if int(history[0]["passed"]) == 1:
            return

        for r_idx in range(1, args.max_rounds + 1):
            prev_done = existing.get((tid, r_idx))
            if prev_done is not None:
                history.append(prev_done)
                if int(prev_done.get("passed", 0)) == 1:
                    return
                continue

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
                tqdm.write(f"[Error] {tid} r={r_idx} API call failed: {exc}")
                return

            code = extract_python_code(res.raw_response, entry_point=entry_point)
            ev = evaluate_solution(code, task["test"], timeout=args.eval_timeout)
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
                curr_code=code,
                source_code=str(base_rec.get("extracted_code", "")),
            )
            # Billing guard: completion_tokens ALREADY includes reasoning_tokens!
            cost_usd = compute_usd_cost(config.alias, res.prompt_tokens, res.completion_tokens)
            rrat = _compute_reasoning_ratio(res.reasoning_tokens, res.completion_tokens)

            rec = {
                "task_id": tid,
                "split": split_tag,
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
                "reasoning_ratio": float(rrat),
                "reasoning_chars": len(res.reasoning_content or ""),
                "total_tokens": int(res.total_tokens),
                "cost_usd": float(cost_usd),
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

            with stats_lock:
                session_calls += 1
                session_passes += passed
                session_cost += cost_usd

            if passed == 1:
                return  # Early Exit on unit-test pass

    if pending:
        n_workers = max(1, args.workers)
        if n_workers == 1:
            for tid in tqdm(pending, desc=f"Think{think_tag} Repair {split}", unit="task"):
                _run_task(tid)
        else:
            with ThreadPoolExecutor(max_workers=n_workers) as ex:
                futs = {ex.submit(_run_task, tid): tid for tid in pending}
                for fut in tqdm(
                    as_completed(futs),
                    total=len(futs),
                    desc=f"Think{think_tag} Repair {split}",
                    unit="task",
                ):
                    fut.result()

    print(
        f"[14_reasoning] Session done: calls={session_calls}, passes={session_passes}, "
        f"cost=${session_cost:.4f}, errors={session_errors}"
    )
    stats = _print_reasoning_summary(
        label=f"{split_tag}/{model_tag}",
        traj_path=traj_path,
        target_ids=summary_ids,
        existing=existing,
        max_rounds=args.max_rounds,
        include_c0_in_api_stats=False,
    )
    if args.limit is not None:
        _print_budget_projection(stats, workers=args.workers)


# ==============================================================================
# Mode 1.2: Full-Strong Reasoning Control Collection (ThinkLow C0 + T=max_rounds)
# ==============================================================================


def run_collect_full_strong(args: argparse.Namespace) -> None:
    """Generate + eval DeepSeek reasoning C0, then iteratively repair r=1..max_rounds on r0_pass==0."""
    split = args.split
    thinking = args.thinking
    paths = get_phase6_paths(split, thinking=thinking)
    out_dir = paths["full_strong_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.max_tokens < 8192:
        print(
            f"[Warning] --max-tokens={args.max_tokens} is below 8192 for reasoning mode "
            f"(thinking={thinking}); recommended >= 16384!"
        )

    config = load_model_config(
        model_alias=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
        model_name=args.model_name,
        thinking=thinking,
    )
    think_tag = sanitize_model_tag(thinking)
    model_tag = sanitize_model_tag(args.model_tag or f"{config.alias}_think{think_tag}")
    split_tag = f"think{think_tag}_full_strong_{split}"

    raw_c0_path = out_dir / f"raw_c0_{model_tag}.jsonl"
    eval_c0_path = out_dir / f"eval_c0_{model_tag}.jsonl"
    traj_path = args.output or (out_dir / f"trajectories_{model_tag}.jsonl")

    tasks = load_tasks(split)
    task_map = {t["task_id"]: t for t in tasks}
    target_tasks = tasks[: args.limit] if args.limit is not None else tasks
    target_ids = [t["task_id"] for t in target_tasks]

    # Step 1: Generate DeepSeek-ThinkLow Round 0 C0
    raw_c0_map: dict[str, dict[str, Any]] = {}
    for rec in load_jsonl(raw_c0_path):
        tid = rec.get("task_id")
        if tid and (rec.get("extracted_code") or "").strip():
            raw_c0_map[str(tid)] = rec

    pending_c0 = [t for t in target_tasks if t["task_id"] not in raw_c0_map]
    print(
        f"[14_full_strong] Split={split} | Model={config.model_name} (thinking={config.thinking}) | "
        f"Target={len(target_tasks)} | C0 Done={len(target_tasks) - len(pending_c0)} | "
        f"C0 Pending={len(pending_c0)} | Workers={args.workers}"
    )

    c0_lock = threading.Lock()
    c0_errors = 0

    def _gen_c0(task: dict[str, Any]) -> None:
        nonlocal c0_errors
        tid = task["task_id"]
        ep = task.get("entry_point", "task_func")
        messages = build_generation_messages(task["instruct_prompt"])
        client = create_openai_client(config, timeout=args.timeout)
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
            with c0_lock:
                c0_errors += 1
            tqdm.write(f"[Error] Full-Strong C0 {tid} failed: {exc}")
            return

        code = extract_python_code(res.raw_response, entry_point=ep)
        cost_usd = compute_usd_cost(config.alias, res.prompt_tokens, res.completion_tokens)
        rrat = _compute_reasoning_ratio(res.reasoning_tokens, res.completion_tokens)
        rec = {
            "task_id": tid,
            "model_alias": config.alias,
            "model_tag": model_tag,
            "model_name": config.model_name,
            "thinking": config.thinking or "auto",
            "entry_point": ep,
            "temperature": args.temperature,
            "raw_response": res.raw_response,
            "extracted_code": code,
            "prompt_tokens": int(res.prompt_tokens),
            "completion_tokens": int(res.completion_tokens),
            "reasoning_tokens": int(res.reasoning_tokens),
            "reasoning_ratio": float(rrat),
            "reasoning_chars": len(res.reasoning_content or ""),
            "total_tokens": int(res.total_tokens),
            "cost_usd": float(cost_usd),
            "latency_sec": float(res.latency_sec),
            "finish_reason": res.finish_reason,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        with c0_lock:
            if tid not in raw_c0_map:
                append_jsonl_record(raw_c0_path, rec)
                raw_c0_map[tid] = rec

    if pending_c0:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_gen_c0, t): t["task_id"] for t in pending_c0}
            for fut in tqdm(
                as_completed(futs),
                total=len(futs),
                desc=f"Full-Strong C0 Gen {split}",
                unit="task",
            ):
                fut.result()

    # Step 2: Sandbox-evaluate DeepSeek-ThinkLow Round 0 C0
    eval_c0_map: dict[str, dict[str, Any]] = {
        str(r["task_id"]): r
        for r in load_jsonl(eval_c0_path)
        if r.get("task_id") and "r0_pass" in r
    }
    pending_ev = [tid for tid in target_ids if tid in raw_c0_map and tid not in eval_c0_map]
    print(
        f"[14_full_strong] C0 Eval: done={len(target_ids) - len(pending_ev)} | pending={len(pending_ev)}"
    )

    ev_lock = threading.Lock()

    def _eval_c0(tid: str) -> None:
        res = evaluate_solution(
            raw_c0_map[tid].get("extracted_code", ""),
            task_map[tid]["test"],
            timeout=args.eval_timeout,
        )
        nf = int(res.get("num_failures", 0))
        ne = int(res.get("num_errors", 0))
        tr = int(res.get("tests_run", 0))
        passed = int(res["passed"])
        rec = {
            "task_id": tid,
            "model_alias": config.alias,
            "model_tag": model_tag,
            "r0_pass": passed,
            "r0_status": str(res["status"]),
            "r0_tests_run": tr,
            "r0_num_failures": nf,
            "r0_num_errors": ne,
            "r0_failed_tests_count": nf + ne,
            "r0_fail_ratio": round((nf + ne) / max(1, tr), 4)
            if tr > 0
            else (0.0 if passed else 1.0),
            "r0_error": str(res.get("error", "")),
            "r0_eval_sec": float(res.get("eval_sec", 0.0)),
            "timestamp": datetime.now(UTC).isoformat(),
        }
        with ev_lock:
            if tid not in eval_c0_map:
                append_jsonl_record(eval_c0_path, rec)
                eval_c0_map[tid] = rec

    if pending_ev:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_eval_c0, tid): tid for tid in pending_ev}
            for fut in tqdm(
                as_completed(futs),
                total=len(futs),
                desc=f"Full-Strong C0 Eval {split}",
                unit="task",
            ):
                fut.result()

    # Step 3: Materialize R0 into trajectories JSONL and run iterative repair r=1..max_rounds
    existing = load_trajectory_index(traj_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(traj_path, rec)
            existing[key] = rec

    valid_ids = [tid for tid in target_ids if tid in raw_c0_map and tid in eval_c0_map]
    for tid in valid_ids:
        if (tid, 0) not in existing:
            c0 = raw_c0_map[tid]
            ev0 = eval_c0_map[tid]
            r0_pass = int(ev0["r0_pass"])
            diag = compute_ci_diagnostics(
                passed=r0_pass,
                status=str(ev0["r0_status"]),
                raw_error=str(ev0.get("r0_error", "")),
                tests_run=int(ev0.get("r0_tests_run", 0)),
                num_failures=int(ev0.get("r0_num_failures", 0)),
                num_errors=int(ev0.get("r0_num_errors", 0)),
                max_trace_chars=args.max_trace_chars,
            )
            prog = compute_progress_features(
                prev_rec=None,
                curr_diag=diag,
                curr_passed=r0_pass,
                curr_code=str(c0.get("extracted_code", "")),
            )
            p_tok = int(c0.get("prompt_tokens", 0))
            c_tok = int(c0.get("completion_tokens", 0))
            r_tok = int(c0.get("reasoning_tokens", 0))
            r0_rec = {
                "task_id": tid,
                "split": split_tag,
                "model_tag": model_tag,
                "round_idx": 0,
                "round_model_alias": config.alias,
                "round_model_name": str(c0.get("model_name", config.model_name)),
                "round_thinking": str(c0.get("thinking", config.thinking or "auto")),
                "is_bootstrapped": False,
                "reverted_to_best": False,
                "source_round_idx": 0,
                "passed": r0_pass,
                "status": str(ev0["r0_status"]),
                "early_exit": bool(r0_pass == 1),
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "reasoning_tokens": r_tok,
                "reasoning_ratio": _compute_reasoning_ratio(r_tok, c_tok),
                "reasoning_chars": int(c0.get("reasoning_chars", 0)),
                "total_tokens": int(c0.get("total_tokens", p_tok + c_tok)),
                "cost_usd": float(c0.get("cost_usd", compute_usd_cost(config.alias, p_tok, c_tok))),
                "latency_sec": float(c0.get("latency_sec", 0.0)),
                "eval_sec": float(ev0.get("r0_eval_sec", 0.0)),
                "finish_reason": c0.get("finish_reason", "stop"),
                "extracted_code": str(c0.get("extracted_code", "")),
                "raw_error": str(ev0.get("r0_error", "")),
                **diag,
                **prog,
                "timestamp": str(ev0.get("timestamp", datetime.now(UTC).isoformat())),
            }
            _persist(r0_rec)

    if args.c0_only:
        _print_reasoning_summary(
            label=f"{split_tag} (C0 Only)",
            traj_path=traj_path,
            target_ids=valid_ids,
            existing=existing,
            max_rounds=0,
            include_c0_in_api_stats=True,
        )
        return

    failed_ids = [tid for tid in valid_ids if int(existing[(tid, 0)]["passed"]) == 0]

    def _needs_more(tid: str) -> bool:
        for r_i in range(args.max_rounds + 1):
            rec = existing.get((tid, r_i))
            if rec is None:
                return True
            if int(rec.get("passed", 0)) == 1:
                return False
        return False

    pending_rep = [tid for tid in failed_ids if _needs_more(tid)]
    print(
        f"[14_full_strong] C0 Pass@1={len(valid_ids) - len(failed_ids)}/{len(valid_ids)} "
        f"({100.0 * (len(valid_ids) - len(failed_ids)) / max(1, len(valid_ids)):.2f}%) | "
        f"Repair Failed={len(failed_ids)} | Pending Repair={len(pending_rep)}"
    )

    rep_errors = 0
    rep_lock = threading.Lock()

    def _repair_one(tid: str) -> None:
        nonlocal rep_errors
        task = task_map[tid]
        ep = task.get("entry_point", "task_func")
        client = create_openai_client(config, timeout=args.timeout)
        history = [existing[(tid, 0)]]
        if int(history[0]["passed"]) == 1:
            return

        for r_idx in range(1, args.max_rounds + 1):
            prev_done = existing.get((tid, r_idx))
            if prev_done is not None:
                history.append(prev_done)
                if int(prev_done.get("passed", 0)) == 1:
                    return
                continue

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
                with rep_lock:
                    rep_errors += 1
                tqdm.write(f"[Error] Full-Strong Repair {tid} r={r_idx} failed: {exc}")
                return

            code = extract_python_code(res.raw_response, entry_point=ep)
            ev = evaluate_solution(code, task["test"], timeout=args.eval_timeout)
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
                curr_code=code,
                source_code=str(base_rec.get("extracted_code", "")),
            )
            cost_usd = compute_usd_cost(config.alias, res.prompt_tokens, res.completion_tokens)
            rrat = _compute_reasoning_ratio(res.reasoning_tokens, res.completion_tokens)
            rec = {
                "task_id": tid,
                "split": split_tag,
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
                "reasoning_ratio": float(rrat),
                "reasoning_chars": len(res.reasoning_content or ""),
                "total_tokens": int(res.total_tokens),
                "cost_usd": float(cost_usd),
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

    if pending_rep:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_repair_one, tid): tid for tid in pending_rep}
            for fut in tqdm(
                as_completed(futs),
                total=len(futs),
                desc=f"Full-Strong Repair {split}",
                unit="task",
            ):
                fut.result()

    print(f"[14_full_strong] Errors: c0={c0_errors}, repair={rep_errors}")
    _print_reasoning_summary(
        label=f"{split_tag}/{model_tag}",
        traj_path=traj_path,
        target_ids=valid_ids,
        existing=existing,
        max_rounds=args.max_rounds,
        include_c0_in_api_stats=True,
    )


# ==============================================================================
# Mode 1.3: 3-Model Aligned Dataset & Leak-Free Step Table Export
# ==============================================================================


def run_export(args: argparse.Namespace) -> None:
    """Merge read-only Qwen & DS-NoThink with DS-ThinkLow into aligned wide and step CSVs."""
    split = args.split
    thinking = args.thinking
    think_tag = sanitize_model_tag(thinking)
    paths = get_phase6_paths(split, thinking=thinking)
    out_dir = paths["weak_start_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = load_tasks(split)
    ordered_ids = [t["task_id"] for t in tasks]

    static_map: dict[str, dict[str, Any]] = {}
    if paths["static_csv"].exists():
        static_map = pd.read_csv(paths["static_csv"]).set_index("task_id").to_dict(orient="index")

    q_idx = load_trajectory_index(paths["ro_qwen_traj"])
    nt_idx = load_trajectory_index(paths["ro_ds_nothink_traj"])
    tl_path = out_dir / f"trajectories_deepseek_think{think_tag}.jsonl"
    if not tl_path.exists():
        raise FileNotFoundError(f"Missing ThinkLow weak-start trajectory: {tl_path}")
    tl_idx = load_trajectory_index(tl_path)

    max_rounds = args.max_rounds
    task_rows: list[dict[str, Any]] = []
    step_rows: list[dict[str, Any]] = []

    for tid in ordered_ids:
        if (tid, 0) not in q_idx or (tid, 0) not in nt_idx or (tid, 0) not in tl_idx:
            continue

        r0 = q_idx[(tid, 0)]
        r0_pass = int(r0["passed"])
        st = static_map.get(tid, {})

        row: dict[str, Any] = {
            "task_id": tid,
            "split": f"think{think_tag}_weak_start_{split}",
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

        model_specs = (
            ("qwen", q_idx),
            ("ds_nothink", nt_idx),
            ("ds_thinklow", tl_idx),
        )
        for m, idx in model_specs:
            cum_pass = r0_pass
            pass_round = 0 if r0_pass == 1 else -1
            rounds_used = tot_ptok = tot_ctok = tot_rtok = tot_tok = len_trunc = 0
            tot_usd = tot_lat = tot_ev = 0.0
            for r in range(1, max_rounds + 1):
                rec = idx.get((tid, r))
                if rec is not None and r0_pass == 0:
                    r_pass = int(rec["passed"])
                    if r_pass == 1 and cum_pass == 0:
                        pass_round = r
                    cum_pass = max(cum_pass, r_pass)
                    rounds_used += 1
                    pt = int(rec.get("prompt_tokens", 0))
                    ct = int(rec.get("completion_tokens", 0))
                    rt = int(rec.get("reasoning_tokens", 0))
                    tt = int(rec.get("total_tokens", pt + ct))
                    usd = float(rec.get("cost_usd", 0.0))
                    lat = float(rec.get("latency_sec", 0.0))
                    ev = float(rec.get("eval_sec", 0.0))
                    if str(rec.get("finish_reason", "")) == "length":
                        len_trunc += 1
                    tot_ptok += pt
                    tot_ctok += ct
                    tot_rtok += rt
                    tot_tok += tt
                    tot_usd += usd
                    tot_lat += lat
                    tot_ev += ev
                    row[f"{m}_r{r}_cum_pass"] = cum_pass
                    row[f"{m}_r{r}_cost_usd"] = usd
                    row[f"{m}_r{r}_latency_sec"] = lat
                    row[f"{m}_r{r}_reasoning_tokens"] = rt
                else:
                    row[f"{m}_r{r}_cum_pass"] = cum_pass
                    row[f"{m}_r{r}_cost_usd"] = 0.0
                    row[f"{m}_r{r}_latency_sec"] = 0.0
                    row[f"{m}_r{r}_reasoning_tokens"] = 0

            row[f"{m}_final_pass"] = cum_pass
            row[f"{m}_repaired"] = int(r0_pass == 0 and cum_pass == 1)
            row[f"{m}_pass_round"] = pass_round
            row[f"{m}_rounds_used"] = rounds_used
            row[f"{m}_total_repair_prompt_tokens"] = tot_ptok
            row[f"{m}_total_repair_completion_tokens"] = tot_ctok
            row[f"{m}_total_repair_reasoning_tokens"] = tot_rtok
            row[f"{m}_avg_reasoning_ratio"] = _compute_reasoning_ratio(tot_rtok, tot_ctok)
            row[f"{m}_total_repair_tokens"] = tot_tok
            row[f"{m}_total_repair_cost_usd"] = tot_usd
            row[f"{m}_total_repair_latency_sec"] = tot_lat
            row[f"{m}_total_repair_eval_sec"] = tot_ev
            row[f"{m}_finish_length_calls"] = len_trunc

        q_rep = int(row["qwen_repaired"])
        nt_rep = int(row["ds_nothink_repaired"])
        tl_rep = int(row["ds_thinklow_repaired"])

        # Table 7 Regret ground truths (2-tier Qwen vs ThinkLow, Qwen vs NoThink, and 3-tier NoThink vs ThinkLow)
        row["y_regret_q_vs_tl"] = int(r0_pass == 0 and q_rep == 0 and tl_rep == 1)
        row["is_dual_fail_q_vs_tl"] = int(r0_pass == 0 and q_rep == 0 and tl_rep == 0)
        row["is_both_pass_q_vs_tl"] = int(r0_pass == 0 and q_rep == 1 and tl_rep == 1)
        row["is_qwen_only_q_vs_tl"] = int(r0_pass == 0 and q_rep == 1 and tl_rep == 0)

        row["y_regret_q_vs_nt"] = int(r0_pass == 0 and q_rep == 0 and nt_rep == 1)
        row["is_dual_fail_q_vs_nt"] = int(r0_pass == 0 and q_rep == 0 and nt_rep == 0)
        row["y_regret_nt_vs_tl"] = int(r0_pass == 0 and nt_rep == 0 and tl_rep == 1)
        row["is_dual_fail_nt_vs_tl"] = int(r0_pass == 0 and nt_rep == 0 and tl_rep == 0)
        row["is_tri_fail"] = int(r0_pass == 0 and q_rep == 0 and nt_rep == 0 and tl_rep == 0)

        # Compatibility aliases for Stage 12 helper utilities (Qwen vs ThinkLow as primary pair)
        row["y_small_pass_t4"] = q_rep
        row["y_large_pass_t4"] = tl_rep
        row["y_regret_t4"] = row["y_regret_q_vs_tl"]
        row["is_dual_fail_t4"] = row["is_dual_fail_q_vs_tl"]
        task_rows.append(row)

        # Leak-free step rows: at decision step r (1..max_rounds), features come STRICTLY from r-1!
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
                rem_budget = max_rounds - r + 1
                nt_pass_rem = int(
                    any(
                        int(nt_idx[(tid, k)]["passed"]) == 1
                        for k in range(1, rem_budget + 1)
                        if (tid, k) in nt_idx
                    )
                )
                tl_pass_rem = int(
                    any(
                        int(tl_idx[(tid, k)]["passed"]) == 1
                        for k in range(1, rem_budget + 1)
                        if (tid, k) in tl_idx
                    )
                )
                tl_pass_any = int(row["ds_thinklow_repaired"])
                nt_pass_any = int(row["ds_nothink_repaired"])

                step_rows.append(
                    {
                        "task_id": tid,
                        "split": f"think{think_tag}_weak_start_{split}",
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
                        **{scol: float(st.get(scol, 0.0)) for scol in STATIC_FEATURE_COLS},
                        "qwen_pass_r": int(curr_q["passed"]),
                        "qwen_pass_remaining": q_pass_rem,
                        "ds_nothink_pass_remaining": nt_pass_rem,
                        "ds_thinklow_pass_remaining": tl_pass_rem,
                        "ds_nothink_pass_t4": nt_pass_any,
                        "ds_thinklow_pass_t4": tl_pass_any,
                        # Primary 2-tier Qwen vs ThinkLow targets (Table 7: Dual-Fail -> 0)
                        "y_small_pass_step": q_pass_rem,
                        "y_regret_q_vs_tl_step": int(q_pass_rem == 0 and tl_pass_any == 1),
                        "y_dual_fail_q_vs_tl_step": int(q_pass_rem == 0 and tl_pass_any == 0),
                        "y_regret_step": int(q_pass_rem == 0 and tl_pass_any == 1),
                        "y_dual_fail_step": int(q_pass_rem == 0 and tl_pass_any == 0),
                        # Secondary targets for 3-tier ladder (Qwen -> DS-NoThink -> DS-ThinkLow)
                        "y_regret_q_vs_nt_step": int(q_pass_rem == 0 and nt_pass_any == 1),
                        "y_regret_nt_vs_tl_step": int(nt_pass_any == 0 and tl_pass_any == 1),
                        "y_regret_q_to_any_strong_step": int(
                            q_pass_rem == 0 and (nt_pass_any == 1 or tl_pass_any == 1)
                        ),
                        "y_tri_fail_step": int(
                            q_pass_rem == 0 and nt_pass_any == 0 and tl_pass_any == 0
                        ),
                    }
                )

    ds_df = pd.DataFrame(task_rows)
    st_df = pd.DataFrame(step_rows)
    ds_out = out_dir / f"dataset_reasoning_{split}.csv"
    st_out = out_dir / f"steps_reasoning_{split}.csv"
    ds_df.to_csv(ds_out, index=False, encoding="utf-8-sig")
    st_df.to_csv(st_out, index=False, encoding="utf-8-sig")

    n = len(ds_df)
    print(
        f"[14_export] Exported {split} (n={n}, failed_C0={int(ds_df['needs_repair'].sum())}, steps={len(st_df)}):\n"
        f"  Dataset : {ds_out}\n"
        f"  Steps   : {st_out}\n"
        f"  Pass@1  : Qwen-C0={int(ds_df['r0_pass'].sum())}/{n} ({100*ds_df['r0_pass'].mean():.2f}%) | "
        f"Full-Weak(Qwen)={int(ds_df['qwen_final_pass'].sum())}/{n} ({100*ds_df['qwen_final_pass'].mean():.2f}%) | "
        f"Weak+DS-NoThink={int(ds_df['ds_nothink_final_pass'].sum())}/{n} ({100*ds_df['ds_nothink_final_pass'].mean():.2f}%) | "
        f"Weak+DS-ThinkLow={int(ds_df['ds_thinklow_final_pass'].sum())}/{n} ({100*ds_df['ds_thinklow_final_pass'].mean():.2f}%)\n"
        f"  Qwen vs ThinkLow Breakdown: Regret={int(ds_df['y_regret_q_vs_tl'].sum())}, "
        f"Dual-Fail={int(ds_df['is_dual_fail_q_vs_tl'].sum())}, "
        f"Both-Pass={int(ds_df['is_both_pass_q_vs_tl'].sum())}, "
        f"Qwen-Only={int(ds_df['is_qwen_only_q_vs_tl'].sum())}\n"
        f"  3-Tier Breakdown: NoThink->ThinkLow Incremental Regret={int(ds_df['y_regret_nt_vs_tl'].sum())}, "
        f"Tri-Fail={int(ds_df['is_tri_fail'].sum())}"
    )

    # Also export Full-Strong ThinkLow summary CSV if present
    fs_dir = paths["full_strong_dir"]
    fs_traj_path = fs_dir / f"trajectories_deepseek_think{think_tag}.jsonl"
    if fs_traj_path.exists():
        fs_idx = load_trajectory_index(fs_traj_path)
        fs_rows: list[dict[str, Any]] = []
        for tid in ordered_ids:
            if (tid, 0) not in fs_idx:
                continue
            r0 = fs_idx[(tid, 0)]
            cum_pass = int(r0["passed"])
            pass_round = 0 if cum_pass == 1 else -1
            tot_tok = int(r0.get("total_tokens", 0))
            tot_rtok = int(r0.get("reasoning_tokens", 0))
            tot_ctok = int(r0.get("completion_tokens", 0))
            tot_usd = float(r0.get("cost_usd", 0.0))
            tot_lat = float(r0.get("latency_sec", 0.0)) + float(r0.get("eval_sec", 0.0))
            rep_rounds = 0
            rec_row: dict[str, Any] = {
                "task_id": tid,
                "split": f"think{think_tag}_full_strong_{split}",
                "r0_pass": cum_pass,
                "r0_cost_usd": float(r0.get("cost_usd", 0.0)),
                "r0_latency_sec": float(r0.get("latency_sec", 0.0)),
                "r0_reasoning_tokens": int(r0.get("reasoning_tokens", 0)),
            }
            for r in range(1, max_rounds + 1):
                rec = fs_idx.get((tid, r))
                if rec is not None and int(r0["passed"]) == 0:
                    rp = int(rec["passed"])
                    if rp == 1 and cum_pass == 0:
                        pass_round = r
                    cum_pass = max(cum_pass, rp)
                    rep_rounds += 1
                    tot_tok += int(rec.get("total_tokens", 0))
                    tot_rtok += int(rec.get("reasoning_tokens", 0))
                    tot_ctok += int(rec.get("completion_tokens", 0))
                    tot_usd += float(rec.get("cost_usd", 0.0))
                    tot_lat += float(rec.get("latency_sec", 0.0)) + float(rec.get("eval_sec", 0.0))
                rec_row[f"r{r}_cum_pass"] = cum_pass
            rec_row.update(
                {
                    "final_pass": cum_pass,
                    "pass_round": pass_round,
                    "repair_rounds_used": rep_rounds,
                    "total_tokens": tot_tok,
                    "total_reasoning_tokens": tot_rtok,
                    "avg_reasoning_ratio": _compute_reasoning_ratio(tot_rtok, tot_ctok),
                    "total_cost_usd": tot_usd,
                    "total_latency_sec": tot_lat,
                }
            )
            fs_rows.append(rec_row)
        fs_df = pd.DataFrame(fs_rows)
        fs_csv = fs_dir / f"dataset_full_strong_reasoning_{split}.csv"
        fs_df.to_csv(fs_csv, index=False, encoding="utf-8-sig")
        nf = len(fs_df)
        print(
            f"[14_export] Exported Full-Strong ThinkLow ({split}, n={nf}): "
            f"R0={int(fs_df['r0_pass'].sum())}/{nf} ({100*fs_df['r0_pass'].mean():.2f}%) -> "
            f"Final={int(fs_df['final_pass'].sum())}/{nf} ({100*fs_df['final_pass'].mean():.2f}%) | "
            f"Avg USD/1k=${1000*fs_df['total_cost_usd'].mean():.2f} | "
            f"Avg Lat={fs_df['total_latency_sec'].mean():.1f}s -> {fs_csv}"
        )


# ==============================================================================
# Mode 1.4: End-to-End Live Hybrid Multi-Round Routed Execution
# ==============================================================================


def _make_early_stop_record(
    prev_state: dict[str, Any],
    split_tag: str,
    route_tag: str,
    round_idx: int,
    router_prob: float,
    action: str = "early_stop_dualfail",
) -> dict[str, Any]:
    return {
        **prev_state,
        "split": split_tag,
        "model_tag": route_tag,
        "round_idx": round_idx,
        "round_model_alias": "none",
        "round_model_name": "early_stop",
        "round_thinking": "none",
        "tier_model": "early_stop",
        "is_bootstrapped": False,
        "reverted_to_best": False,
        "source_round_idx": int(prev_state["round_idx"]),
        "passed": 0,
        "status": action,
        "early_exit": True,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "reasoning_tokens": 0,
        "reasoning_ratio": 0.0,
        "reasoning_chars": 0,
        "total_tokens": 0,
        "cost_usd": 0.0,
        "latency_sec": 0.0,
        "eval_sec": 0.0,
        "finish_reason": "early_stop",
        "router_prob": float(router_prob),
        "router_action": action,
        "timestamp": datetime.now(UTC).isoformat(),
    }


def run_live_routed(args: argparse.Namespace) -> None:
    """Execute real live multi-round hybrid routing (2-tier or 3-tier) on Holdout-200."""
    art_path = args.router_artifact or (THINKLOW_RESULTS_DIR / "best_reasoning_router_artifact.json")
    if not art_path.exists():
        raise FileNotFoundError(f"Router artifact not found: {art_path}")
    artifact = json.loads(art_path.read_text(encoding="utf-8"))

    split = args.split
    thinking = str(artifact.get("thinking", args.thinking))
    think_tag = sanitize_model_tag(thinking)
    paths = get_phase6_paths(split, thinking=thinking)
    out_dir = paths["weak_start_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    route_tag = sanitize_model_tag(args.model_tag or artifact.get("artifact_name", "live_thinklow"))
    out_path = args.output or (out_dir / f"live_routed_{route_tag}.jsonl")
    split_tag = f"think{think_tag}_weak_start_{split}"

    qwen_cfg = load_model_config("qwen", thinking="disabled")
    ds_nt_cfg = load_model_config("deepseek", thinking="disabled")
    ds_tl_cfg = load_model_config("deepseek", thinking=thinking)

    tasks = load_tasks(split)
    task_map = {t["task_id"]: t for t in tasks}
    ro_qwen_idx = load_trajectory_index(paths["ro_qwen_traj"])

    # Deterministic R1 Qwen cache (exact same Qwen C0 input at temp=0)
    r1_q_cache: dict[str, dict[str, Any]] = {
        tid: rec for (tid, r_i), rec in ro_qwen_idx.items() if r_i == 1
    }

    existing = load_trajectory_index(out_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(out_path, rec)
            existing[key] = rec

    all_ids = [t["task_id"] for t in tasks if (t["task_id"], 0) in ro_qwen_idx]
    failed_ids = [tid for tid in all_ids if int(ro_qwen_idx[(tid, 0)]["passed"]) == 0]
    target_failed = failed_ids[: args.limit] if args.limit is not None else failed_ids
    target_all = target_failed if args.limit is not None else all_ids

    for tid in target_all:
        if (tid, 0) not in existing:
            r0 = _clone_r0_record(ro_qwen_idx[(tid, 0)], split_tag=split_tag, model_tag=route_tag)
            r0["tier_model"] = "qwen_c0"
            r0["router_prob"] = 0.0
            r0["router_action"] = "qwen_c0"
            _persist(r0)

    policy_mode = str(artifact.get("policy_mode", "gated_cascade"))
    max_rounds = int(artifact.get("max_rounds", args.max_rounds))
    qwen_probe_rounds = int(artifact.get("qwen_probe_rounds", 1))
    tau_e = float(artifact.get("tau_escalate", 0.50))
    tau_s = float(artifact.get("tau_stop", 0.15))

    # Optional 3-tier parameters
    is_three_tier = policy_mode == "three_tier_cascade"
    tier2_art = artifact.get("tier2_router", artifact)
    tier3_art = artifact.get("tier3_router", artifact)
    tau_e_t2 = float(artifact.get("tau_escalate_t2", tau_e))
    tau_s_t2 = float(artifact.get("tau_stop_t2", tau_s))
    tau_e_t3 = float(artifact.get("tau_escalate_t3", 0.50))
    tau_s_t3 = float(artifact.get("tau_stop_t3", 0.15))
    nt_probe_rounds = int(artifact.get("nt_probe_rounds", 1))

    def _done(tid: str) -> bool:
        for r_i in range(max_rounds + 1):
            rec = existing.get((tid, r_i))
            if rec is None:
                return False
            if int(rec.get("passed", 0)) == 1 or str(rec.get("router_action", "")).startswith(
                "early_stop"
            ):
                return True
        return True

    pending = [tid for tid in target_failed if not _done(tid)]
    print(
        f"[14_live_routed] Split={split} | Policy={policy_mode} | Artifact={art_path.name}\n"
        f"[14_live_routed] Failed C0={len(target_failed)} | Done={len(target_failed) - len(pending)} | "
        f"Pending={len(pending)} | Workers={args.workers} | Out={out_path}"
    )

    def _call_and_eval(
        tier_model: str,
        task: dict[str, Any],
        history: list[dict[str, Any]],
        r_idx: int,
        p_score: float,
        action: str,
        clients: dict[str, Any],
    ) -> dict[str, Any]:
        ep = task.get("entry_point", "task_func")
        if tier_model == "qwen":
            cfg = qwen_cfg
            cli = clients["qwen"]
            m_tok = DEFAULT_NON_REASONING_MAX_TOKENS
        elif tier_model == "ds_nothink":
            cfg = ds_nt_cfg
            cli = clients["ds_nothink"]
            m_tok = DEFAULT_NON_REASONING_MAX_TOKENS
        elif tier_model == "ds_thinklow":
            cfg = ds_tl_cfg
            cli = clients["ds_thinklow"]
            m_tok = args.max_tokens
        else:
            raise ValueError(f"Unknown tier_model: {tier_model}")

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
            max_tokens=m_tok,
            thinking=cfg.thinking,
        )
        code = extract_python_code(res.raw_response, entry_point=ep)
        ev = evaluate_solution(code, task["test"], timeout=args.eval_timeout)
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
            curr_code=code,
            source_code=str(base_rec.get("extracted_code", "")),
        )
        cost_usd = compute_usd_cost(cfg.alias, res.prompt_tokens, res.completion_tokens)
        rrat = _compute_reasoning_ratio(res.reasoning_tokens, res.completion_tokens)
        return {
            "task_id": task["task_id"],
            "split": split_tag,
            "model_tag": route_tag,
            "round_idx": r_idx,
            "tier_model": tier_model,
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
            "reasoning_ratio": float(rrat),
            "reasoning_chars": len(res.reasoning_content or ""),
            "total_tokens": int(res.total_tokens),
            "cost_usd": float(cost_usd),
            "latency_sec": float(res.latency_sec),
            "eval_sec": float(ev.get("eval_sec", 0.0)),
            "finish_reason": res.finish_reason,
            "extracted_code": code,
            "raw_error": str(ev.get("error", "")),
            **diag,
            **prog,
            "router_prob": float(p_score),
            "router_action": action,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    def _run_one(tid: str) -> None:
        task = task_map[tid]
        clients = {
            "qwen": create_openai_client(qwen_cfg, timeout=DEFAULT_NON_REASONING_TIMEOUT),
            "ds_nothink": create_openai_client(ds_nt_cfg, timeout=DEFAULT_NON_REASONING_TIMEOUT),
            "ds_thinklow": create_openai_client(ds_tl_cfg, timeout=args.timeout),
        }

        history: list[dict[str, Any]] = [existing[(tid, 0)]]
        if int(history[0]["passed"]) == 1:
            return

        current_tier = 1  # 1=qwen, 2=ds_nothink, 3=ds_thinklow
        nt_rounds_done = 0

        for r_idx in range(1, max_rounds + 1):
            prev_done = existing.get((tid, r_idx))
            if prev_done is not None:
                history.append(prev_done)
                tm = str(prev_done.get("tier_model", ""))
                if tm == "ds_thinklow":
                    current_tier = 3
                elif tm == "ds_nothink":
                    current_tier = max(current_tier, 2)
                    nt_rounds_done += 1
                if int(prev_done.get("passed", 0)) == 1 or str(
                    prev_done.get("router_action", "")
                ).startswith("early_stop"):
                    return
                continue

            prev_state = history[-1]

            if not is_three_tier:
                p_reg = predict_router_proba(artifact, prev_state, r_idx)
                if r_idx <= qwen_probe_rounds and current_tier < 3:
                    chosen, action = "qwen", "qwen_probe"
                elif current_tier == 3:
                    chosen, action = "ds_thinklow", "thinklow_continue"
                elif p_reg >= tau_e:
                    chosen, action, current_tier = "ds_thinklow", "escalate_thinklow", 3
                elif p_reg < tau_s:
                    _persist(
                        _make_early_stop_record(
                            prev_state, split_tag, route_tag, r_idx, p_reg, "early_stop_dualfail"
                        )
                    )
                    return
                else:
                    chosen, action = "qwen", "qwen_continue"
                p_used = p_reg
            else:
                # 3-Tier Adaptive Ladder: Qwen -> DS-NoThink -> DS-ThinkLow
                if current_tier == 3:
                    p_used = predict_router_proba(tier3_art, prev_state, r_idx)
                    chosen, action = "ds_thinklow", "thinklow_continue"
                elif r_idx <= qwen_probe_rounds and current_tier == 1:
                    p_used = predict_router_proba(tier2_art, prev_state, r_idx)
                    chosen, action = "qwen", "qwen_probe"
                elif current_tier == 1:
                    p_t2 = predict_router_proba(tier2_art, prev_state, r_idx)
                    p_t3 = predict_router_proba(tier3_art, prev_state, r_idx)
                    p_used = max(p_t2, p_t3)
                    if p_t2 >= tau_e_t2 or p_t3 >= tau_e_t3:
                        # Escalate first to mid-tier DS-NoThink (unless directly high-tier & last round)
                        if r_idx == max_rounds and p_t3 >= tau_e_t3:
                            chosen, action, current_tier = (
                                "ds_thinklow",
                                "escalate_thinklow_direct",
                                3,
                            )
                            p_used = p_t3
                        else:
                            chosen, action, current_tier = "ds_nothink", "escalate_nothink", 2
                            nt_rounds_done += 1
                            p_used = p_t2
                    elif p_t2 < tau_s_t2 and p_t3 < tau_s_t3:
                        _persist(
                            _make_early_stop_record(
                                prev_state, split_tag, route_tag, r_idx, p_used, "early_stop_trifail"
                            )
                        )
                        return
                    else:
                        chosen, action = "qwen", "qwen_continue"
                else:
                    # Currently on Tier-2 (DS-NoThink): after nt_probe_rounds failed, gate Tier-3 ThinkLow!
                    p_t3 = predict_router_proba(tier3_art, prev_state, r_idx)
                    p_used = p_t3
                    if nt_rounds_done < nt_probe_rounds:
                        chosen, action = "ds_nothink", "nothink_probe"
                        nt_rounds_done += 1
                    elif p_t3 >= tau_e_t3:
                        chosen, action, current_tier = "ds_thinklow", "escalate_thinklow", 3
                    elif p_t3 < tau_s_t3:
                        _persist(
                            _make_early_stop_record(
                                prev_state, split_tag, route_tag, r_idx, p_t3, "early_stop_trifail"
                            )
                        )
                        return
                    else:
                        chosen, action = "ds_nothink", "nothink_continue"
                        nt_rounds_done += 1

            # Deterministic R1 Qwen reuse when exact same Qwen C0 input is passed at r=1
            if r_idx == 1 and chosen == "qwen" and tid in r1_q_cache:
                cached = dict(r1_q_cache[tid])
                cached["split"] = split_tag
                cached["model_tag"] = route_tag
                cached["tier_model"] = "qwen"
                cached["reasoning_tokens"] = int(cached.get("reasoning_tokens", 0))
                cached["reasoning_ratio"] = _compute_reasoning_ratio(
                    cached["reasoning_tokens"], int(cached.get("completion_tokens", 0))
                )
                cached["router_prob"] = float(p_used)
                cached["router_action"] = action
                _persist(cached)
                history.append(cached)
                if int(cached["passed"]) == 1:
                    return
                continue

            rec = _call_and_eval(chosen, task, history, r_idx, p_used, action, clients)
            _persist(rec)
            history.append(rec)
            if int(rec["passed"]) == 1:
                return

    if pending:
        n_workers = max(1, args.workers)
        if n_workers == 1:
            for tid in tqdm(pending, desc=f"Live-Routed {split}", unit="task"):
                _run_one(tid)
        else:
            with ThreadPoolExecutor(max_workers=n_workers) as ex:
                futs = {ex.submit(_run_one, tid): tid for tid in pending}
                for fut in tqdm(
                    as_completed(futs),
                    total=len(futs),
                    desc=f"Live-Routed {split}",
                    unit="task",
                ):
                    fut.result()

    _print_reasoning_summary(
        label=f"Live-Routed {split}/{route_tag}",
        traj_path=out_path,
        target_ids=target_all,
        existing=existing,
        max_rounds=max_rounds,
        include_c0_in_api_stats=False,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 14 (Phase 6): Reasoning-Tier Multi-Round Collector & Live Routed Executor."
    )
    parser.add_argument(
        "--mode",
        type=str,
        choices=["collect-repair", "collect-full-strong", "export", "live-routed"],
        required=True,
    )
    parser.add_argument(
        "--split",
        type=str,
        choices=["hard148", "holdout200"],
        required=True,
    )
    parser.add_argument("--model", type=str, default="deepseek")
    parser.add_argument("--model-tag", type=str, default=None)
    parser.add_argument(
        "--thinking",
        type=str,
        choices=["low", "medium", "high"],
        default="low",
        help="DeepSeek reasoning effort level (default: low; medium reserved).",
    )
    parser.add_argument("--model-name", type=str, default=None)
    parser.add_argument("--base-url", type=str, default=None)
    parser.add_argument("--api-key", type=str, default=None)
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--c0-only", action="store_true")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_REASONING_MAX_TOKENS)
    parser.add_argument("--max-trace-chars", type=int, default=1000)
    parser.add_argument("--timeout", type=float, default=DEFAULT_REASONING_TIMEOUT)
    parser.add_argument("--eval-timeout", type=float, default=DEFAULT_EVAL_TIMEOUT)
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--router-artifact", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.mode == "collect-repair":
        run_collect_repair(args)
    elif args.mode == "collect-full-strong":
        run_collect_full_strong(args)
    elif args.mode == "export":
        run_export(args)
    elif args.mode == "live-routed":
        run_live_routed(args)
    else:
        raise ValueError(f"Unsupported mode: {args.mode}")


if __name__ == "__main__":
    main()
