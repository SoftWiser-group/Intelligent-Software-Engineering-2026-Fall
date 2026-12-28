# ruff: noqa: N999
"""Stage 15 (Pilot Experiment): In-Distribution BigCodeBench-Train150 vs Hard-148 Router Training
Evaluated Frozen on BigCodeBench-Holdout200 (Both Weak-Start & Strong-Start Tracks).

Purpose:
  Test whether training the initial Regret-Gated Multi-Round Cascade router on a newly sampled,
  in-distribution non-Hard BigCodeBench training split (n=150, strictly disjoint from both
  BigCodeBench-Hard-148 and BigCodeBench-Holdout-200) improves routing performance on
  BigCodeBench-Holdout-200 compared to the original BigCodeBench-Hard-148 router (and also
  evaluates Combined Hard-148 + Train-150 at zero extra API cost).

Strict Isolation Guarantees:
  - Read-only on ALL existing Phase 1-5 files (`src/01`-`src/14`, `data/hard*`, `data/holdout200`,
    `data/multiround/{hard148,holdout200,qwen_c0_hard148,qwen_c0_holdout200}`, `results/*`).
  - Writes exclusively under:
      - Data   : `data/multiround/bcb_train150/`
      - Output : `results/multiround/train150_vs_hard148/`
  - Hard leakage assertions verify 0 overlap between Train-150, Hard-148, and Holdout-200.

Modes:
  --mode prepare-data   Sample 150 tasks from BigCodeBench-Full \\ (Hard-148 U Holdout-200).
  --mode prepare-c0     Generate + locally evaluate C0 for `--track weak_start` (qwen) or
                        `--track strong_start` (deepseek).
  --mode collect        Collect T_max=4 multi-round repair trajectories for `--track` and `--model`.
  --mode export         Export Stage-11/12/13-compatible wide + step CSV tables for `--track`.
  --mode analyze        Compare Hard-148 vs Train-150 vs Combined (Hard-148 + Train-150)
                        on Holdout-200 for both Weak-Start and Strong-Start tracks.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import sys
import threading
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
    load_bigcodebench_hard,
    load_completed_task_ids,
    load_jsonl,
    load_model_config,
    write_jsonl,
)

TRAIN150_DATA_ROOT = DATA_DIR / "multiround" / "bcb_train150"
TRAIN150_TASKS_PATH = TRAIN150_DATA_ROOT / "bigcodebench_train150.jsonl"
HOLDOUT_TASKS_PATH = DATA_DIR / "holdout200" / "bigcodebench_holdout200.jsonl"
EXP_RESULTS_DIR = RESULTS_DIR / "multiround" / "train150_vs_hard148"


def _load_mod(name: str, rel_path: str):
    path = PROJECT_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S01 = _load_mod("stage01_gen_s15", "src/01_generate.py")
S03 = _load_mod("stage03_eval_s15", "src/03_evaluate.py")
S04 = _load_mod("stage04_risk_s15", "src/04_extract_risk.py")
S11 = _load_mod("stage11_mr_s15", "src/11_multiround_repair.py")
S12 = _load_mod("stage12_ana_s15", "src/12_analyze_multiround_routing.py")
S13 = _load_mod("stage13_weak_s15", "src/13_weak_start_e2e.py")

build_generation_messages = S01.build_generation_messages
evaluate_solution = S03.evaluate_solution
extract_risk_features = S04.extract_risk_features
resolve_ruff_binary = S04._resolve_ruff_binary

compute_usd_cost = S11.compute_usd_cost
compute_ci_diagnostics = S11.compute_ci_diagnostics
compute_progress_features = S11.compute_progress_features
build_multiround_repair_messages = S11.build_multiround_repair_messages
build_r0_record = S11.build_r0_record
load_trajectory_index = S11.load_trajectory_index
STATIC_FEATURE_COLS = S11.STATIC_FEATURE_COLS

mcnemar_exact = S12.mcnemar_exact
configure_plot_style = S12.configure_plot_style
simulate_multiround_policy = S12.simulate_multiround_policy
matched_ratio_random_eval = S12.matched_ratio_random_eval
evaluate_router_hard_and_holdout = S12.evaluate_router_hard_and_holdout
run_online_drift_streaming = S12.run_online_drift_streaming
export_router_artifact = S12.export_router_artifact


def _task_num(tid: str) -> int:
    try:
        return int(tid.split("/")[-1])
    except Exception:
        return 0


def get_track_paths(track: str) -> dict[str, Path | str]:
    if track == "weak_start":
        c0_model = "qwen"
    elif track == "strong_start":
        c0_model = "deepseek"
    else:
        raise ValueError(f"Unsupported track: {track}")
    tdir = TRAIN150_DATA_ROOT / track
    return {
        "track": track,
        "c0_model": c0_model,
        "dir": tdir,
        "raw_c0": tdir / f"raw_c0_{c0_model}.jsonl",
        "eval_c0": tdir / f"eval_c0_{c0_model}.jsonl",
        "traj_qwen": tdir / "trajectories_qwen.jsonl",
        "traj_deepseek": tdir / "trajectories_deepseek.jsonl",
        "dataset_csv": tdir / f"dataset_{track}_train150.csv",
        "steps_csv": tdir / f"steps_{track}_train150.csv",
    }


def load_train150_tasks() -> list[dict[str, Any]]:
    if not TRAIN150_TASKS_PATH.exists():
        raise FileNotFoundError(
            f"Train-150 snapshot not found: {TRAIN150_TASKS_PATH}. Run --mode prepare-data first."
        )
    return load_jsonl(TRAIN150_TASKS_PATH)


def verify_zero_leakage(train_ids: set[str], holdout_ids: set[str], hard_ids: set[str] | None = None) -> None:
    overlap_hold = train_ids & holdout_ids
    if overlap_hold:
        raise AssertionError(
            f"DATA LEAKAGE DETECTED: {len(overlap_hold)} tasks overlap with Holdout-200: {sorted(overlap_hold)[:5]}"
        )
    if hard_ids is not None:
        overlap_hard = train_ids & hard_ids
        if overlap_hard:
            raise AssertionError(
                f"OVERLAP DETECTED: {len(overlap_hard)} tasks overlap with Hard-148: {sorted(overlap_hard)[:5]}"
            )


# ==============================================================================
# Mode 1: Sample Strictly Disjoint 150 Non-Hard Tasks from BigCodeBench-Full
# ==============================================================================


def run_prepare_data(args: argparse.Namespace) -> None:
    hard_tasks = load_bigcodebench_hard()
    holdout_tasks = load_jsonl(HOLDOUT_TASKS_PATH)
    hard_ids = {str(t["task_id"]) for t in hard_tasks}
    holdout_ids = {str(t["task_id"]) for t in holdout_tasks}
    assert len(hard_ids & holdout_ids) == 0, "Existing Hard-148 and Holdout-200 overlap!"

    if TRAIN150_TASKS_PATH.exists() and not args.force:
        tasks = load_jsonl(TRAIN150_TASKS_PATH)
        t_ids = {str(t["task_id"]) for t in tasks}
        verify_zero_leakage(t_ids, holdout_ids, hard_ids)
        print(
            f"[15_exp] Loaded existing strictly disjoint Train-150 snapshot: n={len(tasks)} "
            f"(0 overlap with Hard-148, 0 overlap with Holdout-200) -> {TRAIN150_TASKS_PATH}"
        )
        return

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    from bigcodebench.data import get_bigcodebench

    full_map = get_bigcodebench(subset="full")
    excluded_ids = hard_ids | holdout_ids
    pool = [
        full_map[tid]
        for tid in sorted(full_map.keys(), key=_task_num)
        if tid not in excluded_ids
    ]
    print(
        f"[15_exp] BigCodeBench-Full={len(full_map)} | Hard-148={len(hard_ids)} | "
        f"Holdout-200={len(holdout_ids)} | Disjoint Non-Hard Pool={len(pool)}"
    )

    if args.n_sample > len(pool):
        raise ValueError(f"Requested n_sample={args.n_sample} > pool size {len(pool)}")

    rng = random.Random(args.sample_seed)
    sampled = rng.sample(pool, k=args.n_sample)
    sampled.sort(key=lambda t: _task_num(str(t["task_id"])))

    sampled_ids = {str(t["task_id"]) for t in sampled}
    verify_zero_leakage(sampled_ids, holdout_ids, hard_ids)
    assert len(sampled) == args.n_sample

    TRAIN150_DATA_ROOT.mkdir(parents=True, exist_ok=True)
    write_jsonl(TRAIN150_TASKS_PATH, sampled)
    print(
        f"[15_exp] Saved {len(sampled)} strictly disjoint Non-Hard tasks (seed={args.sample_seed}) "
        f"-> {TRAIN150_TASKS_PATH}\n"
        f"[15_exp] Leakage check PASSED: |Train150 ∩ Holdout200|=0, |Train150 ∩ Hard148|=0"
    )


# ==============================================================================
# Mode 2: Generate & Evaluate C0 (Weak-Start Qwen C0 or Strong-Start DeepSeek C0)
# ==============================================================================


def run_prepare_c0(args: argparse.Namespace) -> None:
    paths = get_track_paths(args.track)
    tdir = Path(paths["dir"])
    tdir.mkdir(parents=True, exist_ok=True)
    c0_model = str(paths["c0_model"])
    raw_path = Path(paths["raw_c0"])
    ev_path = Path(paths["eval_c0"])

    tasks = load_train150_tasks()
    target_tasks = tasks[: args.limit] if args.limit else tasks
    task_map = {str(t["task_id"]): t for t in tasks}

    cfg = load_model_config(c0_model, thinking="disabled")
    done_gen = load_completed_task_ids(raw_path)
    pending_gen = [t for t in target_tasks if str(t["task_id"]) not in done_gen]
    print(
        f"[15_exp] C0 Gen ({args.track} / {cfg.alias}={cfg.model_name}): "
        f"target={len(target_tasks)}, done={len(target_tasks) - len(pending_gen)}, "
        f"pending={len(pending_gen)}, workers={args.workers}"
    )

    write_lock = threading.Lock()
    if pending_gen:
        def _gen_one(task: dict[str, Any]) -> dict[str, Any]:
            tid = str(task["task_id"])
            ep = task.get("entry_point", "task_func")
            messages = build_generation_messages(task["instruct_prompt"])
            client = create_openai_client(cfg, timeout=args.timeout)
            res = call_chat_completion(
                client=client,
                model_name=cfg.model_name,
                messages=messages,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                thinking=cfg.thinking,
            )
            code = extract_python_code(res.raw_response, entry_point=ep)
            return {
                "task_id": tid,
                "model_alias": cfg.alias,
                "model_name": cfg.model_name,
                "entry_point": ep,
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

        gen_errors = 0
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_gen_one, t): str(t["task_id"]) for t in pending_gen}
            for fut in tqdm(as_completed(futs), total=len(futs), desc=f"Train150 {args.track} C0 Gen"):
                tid = futs[fut]
                try:
                    rec = fut.result()
                    with write_lock:
                        append_jsonl_record(raw_path, rec)
                except Exception as exc:  # noqa: BLE001
                    gen_errors += 1
                    tqdm.write(f"[Error] C0 gen failed for {tid}: {exc}")
        if gen_errors:
            print(f"[15_exp] Warning: {gen_errors} C0 gen errors occurred (re-run to resume).")

    # Evaluate C0 locally
    raw_map = {str(r["task_id"]): r for r in load_jsonl(raw_path) if r.get("task_id")}
    done_ev = {str(r["task_id"]) for r in load_jsonl(ev_path) if r.get("task_id") and "r0_pass" in r}
    pending_ev = [
        str(t["task_id"])
        for t in target_tasks
        if str(t["task_id"]) in raw_map and str(t["task_id"]) not in done_ev
    ]
    print(
        f"[15_exp] C0 Eval ({args.track} / {c0_model}): target={len(target_tasks)}, "
        f"done={len(target_tasks) - len(pending_ev)}, pending={len(pending_ev)}"
    )

    if pending_ev:
        def _eval_one(tid: str) -> dict[str, Any]:
            res = evaluate_solution(
                raw_map[tid].get("extracted_code", ""),
                task_map[tid]["test"],
                timeout=args.eval_timeout,
            )
            nf = int(res.get("num_failures", 0))
            ne = int(res.get("num_errors", 0))
            tr = int(res.get("tests_run", 0))
            return {
                "task_id": tid,
                "model_alias": c0_model,
                "r0_pass": int(res["passed"]),
                "r0_status": res["status"],
                "r0_tests_run": tr,
                "r0_num_failures": nf,
                "r0_num_errors": ne,
                "r0_failed_tests_count": nf + ne,
                "r0_fail_ratio": (
                    round((nf + ne) / max(1, tr), 4)
                    if tr > 0
                    else (0.0 if res["passed"] else 1.0)
                ),
                "r0_error": res.get("error", ""),
                "r0_eval_sec": float(res.get("eval_sec", 0.0)),
                "timestamp": datetime.now(UTC).isoformat(),
            }

        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_eval_one, tid): tid for tid in pending_ev}
            for fut in tqdm(as_completed(futs), total=len(futs), desc=f"Train150 {args.track} C0 Eval"):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(ev_path, rec)

    all_ev = {str(r["task_id"]): r for r in load_jsonl(ev_path) if r.get("task_id")}
    n_ev = sum(1 for t in target_tasks if str(t["task_id"]) in all_ev)
    n_pass = sum(int(all_ev[str(t["task_id"])]["r0_pass"]) for t in target_tasks if str(t["task_id"]) in all_ev)
    print(
        f"[15_exp] Train-150 {args.track} ({c0_model} C0) Summary: "
        f"Pass@1={n_pass}/{n_ev} ({100.0 * n_pass / max(1, n_ev):.2f}%) | Failed={n_ev - n_pass}"
    )


# ==============================================================================
# Mode 3: Collect Multi-Round Trajectories (r=1..4 with Early Exit & Rollback)
# ==============================================================================


def run_collect(args: argparse.Namespace) -> None:
    paths = get_track_paths(args.track)
    tdir = Path(paths["dir"])
    tdir.mkdir(parents=True, exist_ok=True)

    cfg = load_model_config(args.model, thinking="disabled")
    model_tag = cfg.alias
    traj_path = tdir / f"trajectories_{model_tag}.jsonl"

    tasks = load_train150_tasks()
    task_map = {str(t["task_id"]): t for t in tasks}
    raw_map = {
        str(r["task_id"]): r
        for r in load_jsonl(Path(paths["raw_c0"]))
        if r.get("task_id") and (r.get("extracted_code") or "").strip()
    }
    ev_map = {
        str(r["task_id"]): r
        for r in load_jsonl(Path(paths["eval_c0"]))
        if r.get("task_id") and "r0_pass" in r
    }

    existing = load_trajectory_index(traj_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(traj_path, rec)
            existing[key] = rec

    all_ids = [str(t["task_id"]) for t in tasks if str(t["task_id"]) in raw_map and str(t["task_id"]) in ev_map]
    failed_ids = [tid for tid in all_ids if int(ev_map[tid]["r0_pass"]) == 0]
    target_failed = failed_ids[: args.limit] if args.limit else failed_ids
    init_ids = target_failed if args.limit else all_ids

    split_label = f"{args.track}_train150"
    for tid in init_ids:
        if (tid, 0) not in existing:
            r0 = build_r0_record(
                split=split_label,
                model_tag=model_tag,
                task_id=tid,
                c0_rec=raw_map[tid],
                ev0_rec=ev_map[tid],
                r0_diag_rec=None,
            )
            _persist(r0)

    def _needs_more(tid: str) -> bool:
        for r_i in range(args.max_rounds + 1):
            rec = existing.get((tid, r_i))
            if rec is None:
                return True
            if int(rec["passed"]) == 1:
                return False
        return False

    pending = [tid for tid in target_failed if _needs_more(tid)]
    print(
        f"[15_exp] Collect {split_label}/{model_tag} ({cfg.model_name}) | MaxRounds={args.max_rounds} | "
        f"Failed C0={len(target_failed)} | Done={len(target_failed) - len(pending)} | Pending={len(pending)}"
    )

    stats_lock = threading.Lock()
    calls = passes = tokens = errors = 0
    cost_sum = 0.0

    def _run_one(tid: str) -> None:
        nonlocal calls, passes, tokens, errors, cost_sum
        task = task_map[tid]
        ep = task.get("entry_point", "task_func")
        client = create_openai_client(cfg, timeout=args.timeout)
        history = [existing[(tid, 0)]]
        if int(history[0]["passed"]) == 1:
            return

        for r_idx in range(1, args.max_rounds + 1):
            prev_done = existing.get((tid, r_idx))
            if prev_done is not None:
                history.append(prev_done)
                if int(prev_done["passed"]) == 1:
                    return
                continue

            messages, base_rec, reverted = build_multiround_repair_messages(
                instruct_prompt=task["instruct_prompt"],
                history=history,
                next_round_idx=r_idx,
                max_trace_chars=1000,
            )
            try:
                res = call_chat_completion(
                    client=client,
                    model_name=cfg.model_name,
                    messages=messages,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    thinking=cfg.thinking,
                )
            except Exception as exc:  # noqa: BLE001
                with stats_lock:
                    errors += 1
                tqdm.write(f"[Error] {split_label}/{model_tag} {tid} r={r_idx} API failed: {exc}")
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
            )
            prog = compute_progress_features(
                prev_rec=history[-1],
                curr_diag=diag,
                curr_passed=passed,
                curr_code=code,
                source_code=str(base_rec.get("extracted_code", "")),
            )
            cost_usd = compute_usd_cost(cfg.alias, res.prompt_tokens, res.completion_tokens)
            rec = {
                "task_id": tid,
                "split": split_label,
                "model_tag": model_tag,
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
                "extracted_code": code,
                "raw_error": str(ev.get("error", "")),
                **diag,
                **prog,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            _persist(rec)
            history.append(rec)
            with stats_lock:
                calls += 1
                passes += passed
                tokens += int(res.total_tokens)
                cost_sum += cost_usd
            if passed == 1:
                return

    if pending:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_run_one, tid): tid for tid in pending}
            for fut in tqdm(as_completed(futs), total=len(futs), desc=f"{split_label}/{model_tag}"):
                fut.result()

    print(
        f"[15_exp] Done {split_label}/{model_tag}: calls={calls}, new_passes={passes}, "
        f"tokens={tokens:,}, cost=${cost_sum:.4f}, errors={errors}"
    )
    S11._print_trajectory_summary(split_label, model_tag, all_ids, existing, args.max_rounds)


# ==============================================================================
# Mode 4: Export Wide & Step CSVs (Exact Stage 11/12/13 Schema)
# ==============================================================================


def run_export(args: argparse.Namespace) -> None:
    tracks = ["weak_start", "strong_start"] if args.track == "both" else [args.track]
    tasks = load_train150_tasks()
    ordered_ids = [str(t["task_id"]) for t in tasks]
    ruff_bin = resolve_ruff_binary()

    for track in tracks:
        paths = get_track_paths(track)
        q_idx = load_trajectory_index(Path(paths["traj_qwen"]))
        d_idx = load_trajectory_index(Path(paths["traj_deepseek"]))
        max_rounds = args.max_rounds
        split_label = f"{track}_train150"

        task_rows: list[dict[str, Any]] = []
        step_rows: list[dict[str, Any]] = []

        for tid in ordered_ids:
            if (tid, 0) not in q_idx or (tid, 0) not in d_idx:
                continue
            r0 = q_idx[(tid, 0)]
            r0_pass = int(r0["passed"])

            # Compute 5 static features from C0 code (for completeness / parity)
            try:
                st = extract_risk_features(str(r0.get("extracted_code", "")), ruff_bin=ruff_bin)
            except Exception:
                st = {}

            row: dict[str, Any] = {
                "task_id": tid,
                "split": split_label,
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
                            "split": split_label,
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
                            "deepseek_pass_remaining": d_pass_rem,
                            "y_small_pass_step": q_pass_rem,
                            "y_regret_step": int(q_pass_rem == 0 and d_pass_rem == 1),
                            "y_dual_fail_step": int(q_pass_rem == 0 and d_pass_rem == 0),
                        }
                    )

        ds_df = pd.DataFrame(task_rows)
        st_df = pd.DataFrame(step_rows)
        ds_df.to_csv(Path(paths["dataset_csv"]), index=False, encoding="utf-8-sig")
        st_df.to_csv(Path(paths["steps_csv"]), index=False, encoding="utf-8-sig")
        n = len(ds_df)
        print(
            f"[15_exp] Exported {split_label}: n={n}, failed_C0={int(ds_df['needs_repair'].sum())}, "
            f"steps={len(st_df)}\n"
            f"  Pass@1 (T=4): C0={int(ds_df['r0_pass'].sum())}/{n} ({100*ds_df['r0_pass'].mean():.2f}%) | "
            f"Always-Qwen={int(ds_df['qwen_final_pass'].sum())}/{n} ({100*ds_df['qwen_final_pass'].mean():.2f}%) | "
            f"Always-DS={int(ds_df['deepseek_final_pass'].sum())}/{n} ({100*ds_df['deepseek_final_pass'].mean():.2f}%)\n"
            f"  Breakdown: Regret={int(ds_df['y_regret_t4'].sum())}, Dual-Fail={int(ds_df['is_dual_fail_t4'].sum())}, "
            f"Both={int(ds_df['is_both_pass_t4'].sum())}, Qwen-Only={int(ds_df['is_qwen_only_t4'].sum())}"
        )


# ==============================================================================
# Mode 5: Full Comparative Analysis on Holdout-200 (Zero Leakage Verified)
# ==============================================================================


def _load_train150_split_data(track: str) -> dict[str, Any]:
    paths = get_track_paths(track)
    ds_df = pd.read_csv(Path(paths["dataset_csv"]))
    st_df = pd.read_csv(Path(paths["steps_csv"]))

    def _idx(p: Path) -> dict[str, dict[int, dict[str, Any]]]:
        out: dict[str, dict[int, dict[str, Any]]] = {}
        for r in load_jsonl(p):
            out.setdefault(str(r["task_id"]), {})[int(r["round_idx"])] = r
        return out

    return {
        "split": f"{track}_train150",
        "ds_df": ds_df,
        "st_df": st_df,
        "q_traj": _idx(Path(paths["traj_qwen"])),
        "d_traj": _idx(Path(paths["traj_deepseek"])),
    }


def _combine_splits(name: str, split_a: dict[str, Any], split_b: dict[str, Any]) -> dict[str, Any]:
    ids_a = set(split_a["ds_df"]["task_id"].astype(str))
    ids_b = set(split_b["ds_df"]["task_id"].astype(str))
    assert len(ids_a & ids_b) == 0, "Cannot combine overlapping splits!"
    ds_df = pd.concat([split_a["ds_df"], split_b["ds_df"]], ignore_index=True)
    st_df = pd.concat([split_a["st_df"], split_b["st_df"]], ignore_index=True)
    q_traj = {**split_a["q_traj"], **split_b["q_traj"]}
    d_traj = {**split_a["d_traj"], **split_b["d_traj"]}
    return {
        "split": name,
        "ds_df": ds_df,
        "st_df": st_df,
        "q_traj": q_traj,
        "d_traj": d_traj,
    }


def _calibrate_v_fix(train_data: dict[str, Any], mult: float = 2.0) -> float:
    """Exact Stage-12/13 convention: 2.0x marginal DS-over-Qwen fix cost on training split."""
    ev_q = simulate_multiround_policy(train_data, None, mode="always_qwen")
    ev_d = simulate_multiround_policy(train_data, None, mode="always_deepseek")
    delta_fixes = max(1, ev_d["passed_tasks"] - ev_q["passed_tasks"])
    delta_usd = ((ev_d["repair_usd_per_1k"] - ev_q["repair_usd_per_1k"]) / 1000.0) * ev_q["n_tasks"]
    return round(mult * (delta_usd / delta_fixes), 4)


def _split_profile(track: str, split_name: str, sdata: dict[str, Any]) -> dict[str, Any]:
    ds = sdata["ds_df"]
    st = sdata["st_df"]
    n = len(ds)
    failed = ds[ds["needs_repair"] == 1]
    n_fail = len(failed)
    return {
        "track": track,
        "split": split_name,
        "n_tasks": n,
        "c0_pass_pct": round(100.0 * float(ds["r0_pass"].mean()), 2),
        "n_failed_c0": n_fail,
        "always_qwen_pass_pct": round(100.0 * float(ds["qwen_final_pass"].mean()), 2),
        "always_ds_pass_pct": round(100.0 * float(ds["deepseek_final_pass"].mean()), 2),
        "gap_ds_minus_qwen_pp": round(
            100.0 * float(ds["deepseek_final_pass"].mean() - ds["qwen_final_pass"].mean()), 2
        ),
        "n_regret_tasks": int(ds["y_regret_t4"].sum()),
        "regret_rate_of_failed_pct": round(100.0 * float(ds["y_regret_t4"].sum()) / max(1, n_fail), 2),
        "n_dualfail_tasks": int(ds["is_dual_fail_t4"].sum()),
        "dualfail_rate_of_failed_pct": round(100.0 * float(ds["is_dual_fail_t4"].sum()) / max(1, n_fail), 2),
        "n_both_pass_tasks": int(ds["is_both_pass_t4"].sum()),
        "n_qwen_only_tasks": int(ds["is_qwen_only_t4"].sum()),
        "n_steps": len(st),
        "step_regret_pos_rate_pct": round(100.0 * float(st["y_regret_step"].mean()), 2),
        "r0_assertion_rate_of_failed_pct": round(
            100.0 * float(failed["r0_error_is_assertion"].mean()), 2
        ) if n_fail else 0.0,
    }


def _plot_comparison(summary_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.6))

    tracks = [
        ("weak_start", "Weak-Start E2E (Qwen C0 -> Adaptive Repair)", "total_usd_per_1k", "Total E2E Cost ($ / 1k tasks)"),
        ("strong_start", "Strong-Start (DeepSeek C0 -> Adaptive Repair)", "repair_usd_per_1k", "Repair Cost ($ / 1k tasks)"),
    ]
    colors = {
        "Hard-148 (Orig OOD)": "#1f77b4",
        "Train-150 (In-Dist Non-Hard)": "#d62728",
        "Combined (Hard-148 + Train-150)": "#2ca02c",
    }

    for row_idx, (track, title, cost_col, cost_lbl) in enumerate(tracks):
        sub = summary_df[summary_df["track"] == track].copy()

        # Left panel: Pareto scatter (Cost vs Pass@1 on Holdout-200)
        ax_p = axes[row_idx, 0]
        bounds = sub[sub["strategy_family"] == "Boundary"]
        for _, b in bounds.iterrows():
            ax_p.scatter(
                b[cost_col], b["pass_at_1_pct"], s=95, marker="D", color="#555555", zorder=4
            )
            ax_p.annotate(
                str(b["label"]),
                (b[cost_col], b["pass_at_1_pct"]),
                xytext=(6, 4),
                textcoords="offset points",
                fontsize=8.2,
                color="#333333",
            )

        casc = sub[
            (sub["policy_mode"] == "gated_cascade")
            & (sub["arch"] == "lr")
            & (sub["v_fix_mode"] == "self_2x")
            & (sub["strategy_family"] == "Frozen Cascade")
        ]
        for _, r in casc.iterrows():
            c = colors.get(str(r["train_source"]), "#333333")
            ax_p.scatter(
                r[cost_col], r["pass_at_1_pct"], s=140, marker="*", color=c, edgecolor="black", linewidth=0.7, zorder=6,
                label=f"Frozen Cascade: {r['train_source']}",
            )
            ax_p.annotate(
                f"{r['train_source'].split(' ')[0]}\n({r['pass_at_1_pct']:.1f}%, ${r[cost_col]:.2f})",
                (r[cost_col], r["pass_at_1_pct"]),
                xytext=(7, -14),
                textcoords="offset points",
                fontsize=8.2,
                fontweight="bold",
                color=c,
            )

        online = sub[
            (sub["strategy_family"] == "Online Rolling-Calib")
            & (sub["v_fix_mode"] == "self_2x")
        ]
        for _, r in online.iterrows():
            c = colors.get(str(r["train_source"]), "#333333")
            ax_p.scatter(
                r[cost_col], r["pass_at_1_pct"], s=75, marker="^", color=c, alpha=0.85, zorder=5,
                label=f"Online Roll: {r['train_source']}",
            )

        ax_p.set_title(f"{title}\nHoldout-200 Cost-Quality Tradeoff", fontsize=10.5, fontweight="bold")
        ax_p.set_xlabel(cost_lbl)
        ax_p.set_ylabel("Holdout-200 Pass@1 (%)")
        ax_p.grid(True, linestyle="--", alpha=0.4)
        ax_p.legend(fontsize=7.5, loc="lower right")

        # Right panel: Grouped bar chart (Holdout Regret ROC-AUC & Delta vs Matched-Random)
        ax_b = axes[row_idx, 1]
        order = ["Hard-148 (Orig OOD)", "Train-150 (In-Dist Non-Hard)", "Combined (Hard-148 + Train-150)"]
        bar_rows = []
        for src in order:
            m = casc[casc["train_source"] == src]
            if len(m) > 0:
                bar_rows.append(m.iloc[0])
        if bar_rows:
            bdf = pd.DataFrame(bar_rows)
            x = np.arange(len(bdf))
            w = 0.26
            ax_b.bar(x - w, bdf["hold_regret_auc"] * 100.0, width=w, label="Holdout Regret AUC (x100)", color="#4c78a8")
            ax_b.bar(x, bdf["pass_at_1_pct"], width=w, label="Holdout Pass@1 (%)", color="#f58518")
            ax_b.bar(x + w, bdf["dual_fail_interception_rate_pct"], width=w, label="Dual-Fail Interception (%)", color="#54a24b")
            for xi, (_, r) in zip(x, bdf.iterrows(), strict=True):
                ax_b.text(xi - w, r["hold_regret_auc"] * 100.0 + 1.0, f"{r['hold_regret_auc']:.3f}", ha="center", fontsize=8)
                ax_b.text(xi, r["pass_at_1_pct"] + 1.0, f"{r['pass_at_1_pct']:.1f}%", ha="center", fontsize=8)
                ax_b.text(xi + w, r["dual_fail_interception_rate_pct"] + 1.0, f"{r['dual_fail_interception_rate_pct']:.1f}%", ha="center", fontsize=8)
            ax_b.set_xticks(x)
            ax_b.set_xticklabels(["Hard-148\n(Orig OOD)", "Train-150\n(In-Dist)", "Combined\n(n=298)"], fontsize=9)
            ax_b.set_ylim(0, 100)
            ax_b.set_title(f"{title}\nFrozen Regret-Gated Cascade (L2-LR) Metrics", fontsize=10.5, fontweight="bold")
            ax_b.set_ylabel("Score / Percentage")
            ax_b.legend(fontsize=8, loc="upper right")
            ax_b.grid(True, axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=300)
    plt.close(fig)


def run_analyze(args: argparse.Namespace) -> None:
    EXP_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Load all datasets for both tracks
    track_data: dict[str, dict[str, dict[str, Any]]] = {
        "weak_start": {
            "hard148": S13._load_weak_split_data("hard148"),
            "train150": _load_train150_split_data("weak_start"),
            "holdout200": S13._load_weak_split_data("holdout200"),
        },
        "strong_start": {
            "hard148": S12.load_split_data("hard148"),
            "train150": _load_train150_split_data("strong_start"),
            "holdout200": S12.load_split_data("holdout200"),
        },
    }

    # Strict programmatic data-leakage verification across every track & split!
    for track, dmap in track_data.items():
        hard_ids = set(dmap["hard148"]["ds_df"]["task_id"].astype(str))
        train_ids = set(dmap["train150"]["ds_df"]["task_id"].astype(str))
        hold_ids = set(dmap["holdout200"]["ds_df"]["task_id"].astype(str))
        verify_zero_leakage(train_ids, hold_ids, hard_ids)
        verify_zero_leakage(hard_ids, hold_ids)
        dmap["combined298"] = _combine_splits(f"{track}_combined298", dmap["hard148"], dmap["train150"])
        comb_ids = set(dmap["combined298"]["ds_df"]["task_id"].astype(str))
        verify_zero_leakage(comb_ids, hold_ids)
        print(
            f"[15_exp] Leakage Check PASSED ({track}): "
            f"|Hard148|={len(hard_ids)}, |Train150|={len(train_ids)}, |Combined|={len(comb_ids)}, "
            f"|Holdout200|={len(hold_ids)} | All overlaps with Holdout200 = 0"
        )

    # 1. Distribution profiles across Hard-148, Train-150, Combined-298, Holdout-200
    profile_rows: list[dict[str, Any]] = []
    for track, dmap in track_data.items():
        for sname in ("hard148", "train150", "combined298", "holdout200"):
            profile_rows.append(_split_profile(track, sname, dmap[sname]))
    profile_df = pd.DataFrame(profile_rows)
    profile_df.to_csv(EXP_RESULTS_DIR / "split_distribution_profiles.csv", index=False, encoding="utf-8-sig")

    # 2. Full evaluation on Holdout-200 for both tracks
    summary_rows: list[dict[str, Any]] = []
    coef_rows: list[dict[str, Any]] = []

    _, ev_fs_hold = S13._load_full_strong_control("holdout200")

    for track in ("weak_start", "strong_start"):
        dmap = track_data[track]
        hold = dmap["holdout200"]

        ev_c0 = simulate_multiround_policy(hold, None, mode="c0_only")
        ev_small = simulate_multiround_policy(hold, None, mode="always_qwen")
        ev_large = simulate_multiround_policy(hold, None, mode="always_deepseek")
        ev_rule = simulate_multiround_policy(hold, None, mode="zeroshot_rule")

        # Reference cost baseline: Full-Strong total USD for weak_start, Always-Large repair USD for strong_start
        ref_cost_base_total = ev_fs_hold["total_usd_per_1k"]
        ref_cost_base_repair = ev_large["repair_usd_per_1k"]

        # Original Hard-148 V_fix values matching Stage 12 ($0.085) & Stage 13 (2.0x Hard-148 marginal cost)
        orig_v_fix = (
            _calibrate_v_fix(dmap["hard148"], mult=2.0)
            if track == "weak_start"
            else 0.085
        )

        # Record static boundaries
        boundary_specs = [
            ("C0 Only", ev_c0),
            ("Always-Small (Qwen T=4)", ev_small),
            ("Always-Large (DeepSeek T=4)", ev_large),
            ("Zero-Shot CI-Progress Rule", ev_rule),
        ]
        if track == "weak_start":
            boundary_specs.append(("Full-Strong Control (DS C0 + DS T=4)", ev_fs_hold))

        for lbl, ev_b in boundary_specs:
            p_vs_s, _, _ = mcnemar_exact(ev_small["pass_vec"], ev_b["pass_vec"])
            p_vs_l, _, _ = mcnemar_exact(ev_large["pass_vec"], ev_b["pass_vec"])
            p_vs_fs, _, _ = mcnemar_exact(ev_fs_hold["pass_vec"], ev_b["pass_vec"])
            summary_rows.append(
                {
                    "track": track,
                    "strategy_family": "Boundary",
                    "label": lbl,
                    "train_source": "None",
                    "policy_mode": "boundary",
                    "arch": "none",
                    "v_fix_mode": "none",
                    "v_fix_usd": np.nan,
                    "tau_escalate": np.nan,
                    "tau_stop": np.nan,
                    "train_oof_auc": np.nan,
                    "hold_regret_auc": np.nan,
                    "passed_tasks": ev_b["passed_tasks"],
                    "pass_at_1_pct": round(ev_b["pass_at_1_pct"], 2),
                    "delta_vs_hard148_pp": np.nan,
                    "mcnemar_p_vs_hard148": np.nan,
                    "mcnemar_p_vs_small": round(p_vs_s, 6),
                    "mcnemar_p_vs_large": round(p_vs_l, 6),
                    "mcnemar_p_vs_full_strong": round(p_vs_fs, 6),
                    "delta_vs_random_pp": 0.0,
                    "total_usd_per_1k": round(ev_b["total_usd_per_1k"], 2),
                    "repair_usd_per_1k": round(ev_b["repair_usd_per_1k"], 2),
                    "repair_saving_vs_large_pct": round(
                        100.0 * (1.0 - ev_b["repair_usd_per_1k"] / max(1e-9, ref_cost_base_repair)), 2
                    ),
                    "total_saving_vs_full_strong_pct": round(
                        100.0 * (1.0 - ev_b["total_usd_per_1k"] / max(1e-9, ref_cost_base_total)), 2
                    ),
                    "dual_fail_waste_rate_pct": round(ev_b["dual_fail_waste_rate_pct"], 2),
                    "dual_fail_interception_rate_pct": round(ev_b["dual_fail_interception_rate_pct"], 2),
                    "qwen_calls": ev_b["qwen_calls"],
                    "deepseek_calls": ev_b["deepseek_calls"],
                    "early_stop_tasks": ev_b["early_stop_tasks"],
                    "large_route_pct": round(ev_b["large_route_pct"], 1),
                }
            )

        train_sources = [
            ("Hard-148 (Orig OOD)", "hard148", dmap["hard148"]),
            ("Train-150 (In-Dist Non-Hard)", "train150", dmap["train150"]),
            ("Combined (Hard-148 + Train-150)", "combined298", dmap["combined298"]),
        ]

        # Store Hard-148 frozen cascade baseline pass_vec for paired McNemar comparison
        hard_ref_ev: dict[tuple[str, str, str], dict[str, Any]] = {}

        for v_fix_mode in ("self_2x", "matched_orig_vfix"):
            for src_label, src_key, tr_data in train_sources:
                if v_fix_mode == "self_2x":
                    if src_key == "hard148" and track == "strong_start":
                        v_fix = 0.085  # exact Stage 12 default
                    else:
                        v_fix = _calibrate_v_fix(tr_data, mult=2.0)
                else:
                    v_fix = orig_v_fix

                # Evaluate Frozen Cascade (LR, DT2, RF2) + Frozen Pure Routing (LR)
                configs = [
                    ("Frozen Cascade", "gated_cascade", "lr"),
                    ("Frozen Cascade", "gated_cascade", "dt2"),
                    ("Frozen Cascade", "gated_cascade", "rf2"),
                    ("Frozen Pure-Route", "pure_routing", "lr"),
                ]
                casc_lr_res = None
                casc_dt2_res = None

                for fam, pmode, arch in configs:
                    res = evaluate_router_hard_and_holdout(
                        tr_data,
                        hold,
                        target_mode="regret",
                        feature_set="ci_progress",
                        arch=arch,
                        policy_mode=pmode,
                        utility_fix_val_usd=v_fix,
                        seed=args.seed,
                    )
                    if pmode == "gated_cascade" and arch == "lr":
                        casc_lr_res = res
                    if pmode == "gated_cascade" and arch == "dt2":
                        casc_dt2_res = res

                    ev_h = res["hold_ev"]
                    key = (pmode, arch, v_fix_mode)
                    if src_key == "hard148":
                        hard_ref_ev[key] = ev_h

                    ref_h = hard_ref_ev[key]
                    p_vs_hard, _, _ = mcnemar_exact(ref_h["pass_vec"], ev_h["pass_vec"])
                    p_vs_s, _, _ = mcnemar_exact(ev_small["pass_vec"], ev_h["pass_vec"])
                    p_vs_l, _, _ = mcnemar_exact(ev_large["pass_vec"], ev_h["pass_vec"])
                    p_vs_fs, _, _ = mcnemar_exact(ev_fs_hold["pass_vec"], ev_h["pass_vec"])
                    rand_info = matched_ratio_random_eval(
                        hold, ev_h, mode=pmode, n_runs=args.mc_runs, seed=2026
                    )

                    summary_rows.append(
                        {
                            "track": track,
                            "strategy_family": fam,
                            "label": f"{fam} ({arch.upper()}) <- {src_key}",
                            "train_source": src_label,
                            "policy_mode": pmode,
                            "arch": arch,
                            "v_fix_mode": v_fix_mode,
                            "v_fix_usd": v_fix,
                            "tau_escalate": round(res["frozen_tau_e"], 4),
                            "tau_stop": round(res["frozen_tau_s"], 4),
                            "train_oof_auc": round(res["hard_oof_auc"], 4),
                            "hold_regret_auc": round(res["hold_regret_auc"], 4),
                            "passed_tasks": ev_h["passed_tasks"],
                            "pass_at_1_pct": round(ev_h["pass_at_1_pct"], 2),
                            "delta_vs_hard148_pp": round(ev_h["pass_at_1_pct"] - ref_h["pass_at_1_pct"], 2),
                            "mcnemar_p_vs_hard148": round(p_vs_hard, 6),
                            "mcnemar_p_vs_small": round(p_vs_s, 6),
                            "mcnemar_p_vs_large": round(p_vs_l, 6),
                            "mcnemar_p_vs_full_strong": round(p_vs_fs, 6),
                            "delta_vs_random_pp": round(rand_info["delta_vs_random_pp"], 2),
                            "total_usd_per_1k": round(ev_h["total_usd_per_1k"], 2),
                            "repair_usd_per_1k": round(ev_h["repair_usd_per_1k"], 2),
                            "repair_saving_vs_large_pct": round(
                                100.0 * (1.0 - ev_h["repair_usd_per_1k"] / max(1e-9, ref_cost_base_repair)), 2
                            ),
                            "total_saving_vs_full_strong_pct": round(
                                100.0 * (1.0 - ev_h["total_usd_per_1k"] / max(1e-9, ref_cost_base_total)), 2
                            ),
                            "dual_fail_waste_rate_pct": round(ev_h["dual_fail_waste_rate_pct"], 2),
                            "dual_fail_interception_rate_pct": round(ev_h["dual_fail_interception_rate_pct"], 2),
                            "qwen_calls": ev_h["qwen_calls"],
                            "deepseek_calls": ev_h["deepseek_calls"],
                            "early_stop_tasks": ev_h["early_stop_tasks"],
                            "large_route_pct": round(ev_h["large_route_pct"], 1),
                        }
                    )

                    # Export L2-LR cascade artifacts & log learned coefficients once (for self_2x)
                    if v_fix_mode == "self_2x" and pmode == "gated_cascade" and arch == "lr":
                        art_path = EXP_RESULTS_DIR / f"router_{track}_{src_key}_lr.json"
                        export_router_artifact(
                            out_path=art_path,
                            artifact_name=f"{track}_{src_key}_regret_gated_cascade_lr",
                            arch="lr",
                            clf=res["frozen_clf"],
                            feature_names=res["feature_names"],
                            policy_mode="gated_cascade",
                            tau_escalate=res["frozen_tau_e"],
                            tau_stop=res["frozen_tau_s"],
                            qwen_probe_rounds=1,
                            max_rounds=4,
                        )
                        lr_clf = res["frozen_clf"].named_steps["clf"]
                        for fname, w in zip(res["feature_names"], lr_clf.coef_[0], strict=True):
                            coef_rows.append(
                                {
                                    "track": track,
                                    "train_source": src_label,
                                    "feature": fname,
                                    "coef": round(float(w), 5),
                                }
                            )

                # Also run Online Drift-Adaptive Streaming (warm-started from each train source) for self_2x
                if v_fix_mode == "self_2x" and casc_lr_res is not None and casc_dt2_res is not None:
                    for on_fam, method, init_res in [
                        ("Online Rolling-Calib", "rolling_calib", casc_lr_res),
                        ("Online HAT", "hat", casc_dt2_res),
                    ]:
                        on_res = run_online_drift_streaming(
                            tr_data,
                            hold,
                            init_tau_e=init_res["frozen_tau_e"],
                            init_tau_s=init_res["frozen_tau_s"],
                            method=method,
                            policy_mode="gated_cascade",
                        )
                        ev_on = on_res["ev"]
                        ref_h = hard_ref_ev[("gated_cascade", "lr", "self_2x")]
                        p_vs_hard, _, _ = mcnemar_exact(ref_h["pass_vec"], ev_on["pass_vec"])
                        p_vs_s, _, _ = mcnemar_exact(ev_small["pass_vec"], ev_on["pass_vec"])
                        p_vs_l, _, _ = mcnemar_exact(ev_large["pass_vec"], ev_on["pass_vec"])
                        p_vs_fs, _, _ = mcnemar_exact(ev_fs_hold["pass_vec"], ev_on["pass_vec"])
                        rand_on = matched_ratio_random_eval(
                            hold, ev_on, mode="gated_cascade", n_runs=args.mc_runs, seed=2029
                        )
                        summary_rows.append(
                            {
                                "track": track,
                                "strategy_family": on_fam,
                                "label": f"{on_fam} <- {src_key}",
                                "train_source": src_label,
                                "policy_mode": "gated_cascade",
                                "arch": method,
                                "v_fix_mode": v_fix_mode,
                                "v_fix_usd": v_fix,
                                "tau_escalate": round(init_res["frozen_tau_e"], 4),
                                "tau_stop": round(init_res["frozen_tau_s"], 4),
                                "train_oof_auc": round(init_res["hard_oof_auc"], 4),
                                "hold_regret_auc": np.nan,
                                "passed_tasks": ev_on["passed_tasks"],
                                "pass_at_1_pct": round(ev_on["pass_at_1_pct"], 2),
                                "delta_vs_hard148_pp": round(ev_on["pass_at_1_pct"] - ref_h["pass_at_1_pct"], 2),
                                "mcnemar_p_vs_hard148": round(p_vs_hard, 6),
                                "mcnemar_p_vs_small": round(p_vs_s, 6),
                                "mcnemar_p_vs_large": round(p_vs_l, 6),
                                "mcnemar_p_vs_full_strong": round(p_vs_fs, 6),
                                "delta_vs_random_pp": round(rand_on["delta_vs_random_pp"], 2),
                                "total_usd_per_1k": round(ev_on["total_usd_per_1k"], 2),
                                "repair_usd_per_1k": round(ev_on["repair_usd_per_1k"], 2),
                                "repair_saving_vs_large_pct": round(
                                    100.0 * (1.0 - ev_on["repair_usd_per_1k"] / max(1e-9, ref_cost_base_repair)), 2
                                ),
                                "total_saving_vs_full_strong_pct": round(
                                    100.0 * (1.0 - ev_on["total_usd_per_1k"] / max(1e-9, ref_cost_base_total)), 2
                                ),
                                "dual_fail_waste_rate_pct": round(ev_on["dual_fail_waste_rate_pct"], 2),
                                "dual_fail_interception_rate_pct": round(ev_on["dual_fail_interception_rate_pct"], 2),
                                "qwen_calls": ev_on["qwen_calls"],
                                "deepseek_calls": ev_on["deepseek_calls"],
                                "early_stop_tasks": ev_on["early_stop_tasks"],
                                "large_route_pct": round(ev_on["large_route_pct"], 1),
                            }
                        )

    summary_df = pd.DataFrame(summary_rows)
    coef_df = pd.DataFrame(coef_rows)
    summary_df.to_csv(EXP_RESULTS_DIR / "holdout200_train_source_comparison.csv", index=False, encoding="utf-8-sig")
    coef_df.to_csv(EXP_RESULTS_DIR / "lr_feature_weights_comparison.csv", index=False, encoding="utf-8-sig")

    # Pivot LR feature weights for easy inspection
    piv = coef_df.pivot_table(index=["track", "feature"], columns="train_source", values="coef").reset_index()
    piv.to_csv(EXP_RESULTS_DIR / "lr_feature_weights_pivot.csv", index=False, encoding="utf-8-sig")

    _plot_comparison(summary_df, EXP_RESULTS_DIR / "fig_train150_vs_hard148_holdout200.png")

    print("\n================ DISTRIBUTION PROFILES ================")
    print(profile_df.to_string(index=False))

    print("\n================ HOLDOUT-200 MAIN COMPARISON (self_2x + Boundaries) ================")
    view = summary_df[
        (summary_df["v_fix_mode"].isin(["none", "self_2x"]))
        & (
            (summary_df["strategy_family"] == "Boundary")
            | (summary_df["arch"].isin(["lr", "rolling_calib", "hat"]))
        )
    ][
        [
            "track",
            "strategy_family",
            "train_source",
            "policy_mode",
            "arch",
            "tau_escalate",
            "tau_stop",
            "hold_regret_auc",
            "pass_at_1_pct",
            "delta_vs_hard148_pp",
            "mcnemar_p_vs_hard148",
            "delta_vs_random_pp",
            "total_usd_per_1k",
            "repair_usd_per_1k",
            "dual_fail_interception_rate_pct",
            "large_route_pct",
        ]
    ]
    print(view.to_string(index=False))
    print(f"\n[15_exp] All results saved under: {EXP_RESULTS_DIR}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 15 Pilot Experiment: Train-150 (Disjoint Non-Hard) vs Hard-148 on Holdout-200."
    )
    parser.add_argument(
        "--mode",
        choices=["prepare-data", "prepare-c0", "collect", "export", "analyze"],
        required=True,
    )
    parser.add_argument(
        "--track",
        choices=["weak_start", "strong_start", "both"],
        default="weak_start",
    )
    parser.add_argument("--model", choices=["qwen", "deepseek"], default="qwen")
    parser.add_argument("--n-sample", type=int, default=150)
    parser.add_argument("--sample-seed", type=int, default=2027)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--eval-timeout", type=float, default=20.0)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--mc-runs", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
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
    else:
        raise ValueError(args.mode)


if __name__ == "__main__":
    main()
