# ruff: noqa: N999
"""Stage 13 (Phase 5 Supplement): Weak-Start End-to-End Pipeline (Qwen C0 -> Multi-Round Adaptive Repair)
with Full-Strong Control (DeepSeek C0 + DeepSeek T=4).

Strictly isolated from all Phase 1-4 files and main Phase 5 DeepSeek-C0 outputs:
  - Data   : `data/multiround/qwen_c0_hard148/`, `data/multiround/qwen_c0_holdout200/`
  - Output : `results/multiround/qwen_c0_e2e/`

Modes:
  --mode prepare-c0   Reuse Hard-148 Qwen C0 (probe exact R0 fail counts locally) or generate+eval
                      Holdout-200 Qwen C0 (`temperature=0.0`, checkpoint/resume).
  --mode collect      Collect multi-round repair trajectories (r=1..4 with Early Exit) starting from
                      failing Qwen C0 solutions for `--model qwen` or `--model deepseek`.
  --mode export       Export task-level wide table and round-level decision step table.
  --mode analyze      Run full Weak-Start vs Full-Strong evaluation (Total E2E USD/1k, Pass@1,
                      1,000x Matched-Ratio Random, Table 7 vs Legacy, Online Drift, Cost-Ratio Sweep,
                      and 300-dpi publication figures) + export router artifact JSON.
  --mode live-routed  Execute real end-to-end live hybrid trajectory on Holdout-200 starting from
                      Qwen C0 (`Qwen C0 -> Qwen R1 -> Regret-Gated DeepSeek / Dual-Fail Early-Stop`).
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
    sanitize_model_tag,
)

MULTIROUND_DATA_ROOT = DATA_DIR / "multiround"
E2E_RESULTS_DIR = RESULTS_DIR / "multiround" / "qwen_c0_e2e"


def _load_mod(name: str, rel_path: str):
    path = PROJECT_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S01 = _load_mod("stage01_gen", "src/01_generate.py")
S03 = _load_mod("stage03_eval", "src/03_evaluate.py")
S11 = _load_mod("stage11_mr", "src/11_multiround_repair.py")
S12 = _load_mod("stage12_ana", "src/12_analyze_multiround_routing.py")

build_generation_messages = S01.build_generation_messages
evaluate_solution = S03.evaluate_solution
compute_usd_cost = S11.compute_usd_cost
compute_ci_diagnostics = S11.compute_ci_diagnostics
compute_progress_features = S11.compute_progress_features
build_multiround_repair_messages = S11.build_multiround_repair_messages
build_r0_record = S11.build_r0_record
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
export_router_artifact = S12.export_router_artifact
_reprice_cost = S12._reprice_cost


def get_weak_split_paths(split: str) -> dict[str, Path]:
    if split == "hard148":
        out_dir = MULTIROUND_DATA_ROOT / "qwen_c0_hard148"
        return {
            "tasks": DATA_DIR / "bigcodebench_hard.jsonl",
            "raw_c0": DATA_DIR / "raw_c0_qwen.jsonl",  # Read-only Phase 1 Qwen C0!
            "eval_c0": DATA_DIR / "eval_qwen.jsonl",  # Read-only Phase 1 Qwen eval!
            "r0_diag": out_dir / "r0_fail_diagnostics_qwen.jsonl",
            "static_csv": DATA_DIR / "dataset_qwen.csv",
            "full_strong_dir": MULTIROUND_DATA_ROOT / "hard148",
            "out_dir": out_dir,
        }
    if split == "holdout200":
        out_dir = MULTIROUND_DATA_ROOT / "qwen_c0_holdout200"
        return {
            "tasks": DATA_DIR / "holdout200" / "bigcodebench_holdout200.jsonl",
            "raw_c0": out_dir / "raw_c0_qwen.jsonl",
            "eval_c0": out_dir / "eval_c0_qwen.jsonl",
            "r0_diag": out_dir / "eval_c0_qwen.jsonl",
            "static_csv": DATA_DIR / "holdout200" / "dataset_b2_holdout200.csv",
            "full_strong_dir": MULTIROUND_DATA_ROOT / "holdout200",
            "out_dir": out_dir,
        }
    raise ValueError(f"Unsupported split: {split}")


def load_tasks(split: str) -> list[dict[str, Any]]:
    if split == "hard148":
        return load_bigcodebench_hard()
    return load_jsonl(get_weak_split_paths(split)["tasks"])


# ==============================================================================
# Mode 1: Prepare Weak-Model C0 (Hard-148 local probe / Holdout-200 Qwen C0 gen+eval)
# ==============================================================================


def run_prepare_c0(args: argparse.Namespace) -> None:
    split = args.split
    paths = get_weak_split_paths(split)
    paths["out_dir"].mkdir(parents=True, exist_ok=True)
    tasks = load_tasks(split)
    task_map = {t["task_id"]: t for t in tasks}

    if split == "hard148":
        # Reuse read-only Phase 1 Qwen C0; only probe failed tasks locally for exact failure counts
        raw_map = {str(r["task_id"]): r for r in load_jsonl(paths["raw_c0"]) if r.get("task_id")}
        ev_map = {str(r["task_id"]): r for r in load_jsonl(paths["eval_c0"]) if r.get("task_id")}
        failed_ids = [
            t["task_id"]
            for t in tasks
            if t["task_id"] in raw_map
            and t["task_id"] in ev_map
            and int(ev_map[t["task_id"]]["r0_pass"]) == 0
        ]
        if args.limit:
            failed_ids = failed_ids[: args.limit]

        diag_path = paths["r0_diag"]
        existing = {str(r["task_id"]) for r in load_jsonl(diag_path) if r.get("task_id")}
        pending = [tid for tid in failed_ids if tid not in existing]
        print(
            f"[13_weak_e2e] Hard-148 Qwen C0 reuse: total={len(tasks)}, r0_pass="
            f"{len(tasks) - len(failed_ids)}, failed={len(failed_ids)}, pending_diag={len(pending)}"
        )
        if not pending:
            return
        write_lock = threading.Lock()

        def _probe(tid: str) -> dict[str, Any]:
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
                "r0_probe_status": res["status"],
                "r0_probe_tests_run": tr,
                "r0_num_failures": nf,
                "r0_num_errors": ne,
                "r0_failed_tests_count": nf + ne,
                "r0_fail_ratio": round((nf + ne) / max(1, tr), 4) if tr > 0 else 1.0,
                "timestamp": datetime.now(UTC).isoformat(),
            }

        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_probe, tid): tid for tid in pending}
            for fut in tqdm(as_completed(futs), total=len(futs), desc="Hard Qwen C0 diag"):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(diag_path, rec)
        print(f"[13_weak_e2e] Saved Hard-148 Qwen R0 diagnostics to {diag_path}")
        return

    # Holdout-200: Generate Qwen C0 + evaluate in isolated local sandbox
    target_tasks = tasks[: args.limit] if args.limit else tasks
    raw_path = paths["raw_c0"]
    ev_path = paths["eval_c0"]

    qwen_cfg = load_model_config("qwen", thinking="disabled")
    done_gen = load_completed_task_ids(raw_path)
    pending_gen = [t for t in target_tasks if t["task_id"] not in done_gen]
    print(
        f"[13_weak_e2e] Holdout-200 Qwen C0 Gen: target={len(target_tasks)}, "
        f"done={len(target_tasks) - len(pending_gen)}, pending={len(pending_gen)}"
    )

    write_lock = threading.Lock()
    if pending_gen:
        def _gen_one(task: dict[str, Any]) -> dict[str, Any]:
            tid = task["task_id"]
            ep = task.get("entry_point", "task_func")
            messages = build_generation_messages(task["instruct_prompt"])
            client = create_openai_client(qwen_cfg, timeout=args.timeout)
            res = call_chat_completion(
                client=client,
                model_name=qwen_cfg.model_name,
                messages=messages,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                thinking=qwen_cfg.thinking,
            )
            code = extract_python_code(res.raw_response, entry_point=ep)
            return {
                "task_id": tid,
                "model_alias": "qwen",
                "model_name": qwen_cfg.model_name,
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

        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_gen_one, t): t["task_id"] for t in pending_gen}
            for fut in tqdm(as_completed(futs), total=len(futs), desc="Holdout Qwen C0 Gen"):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(raw_path, rec)

    # Evaluate Qwen C0 in local sandbox
    raw_map = {str(r["task_id"]): r for r in load_jsonl(raw_path) if r.get("task_id")}
    done_ev = {str(r["task_id"]) for r in load_jsonl(ev_path) if r.get("task_id") and "r0_pass" in r}
    pending_ev = [t["task_id"] for t in target_tasks if t["task_id"] in raw_map and t["task_id"] not in done_ev]
    print(
        f"[13_weak_e2e] Holdout-200 Qwen C0 Eval: target={len(target_tasks)}, "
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
                "model_alias": "qwen",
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

        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(_eval_one, tid): tid for tid in pending_ev}
            for fut in tqdm(as_completed(futs), total=len(futs), desc="Holdout Qwen C0 Eval"):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(ev_path, rec)

    all_ev = {str(r["task_id"]): r for r in load_jsonl(ev_path) if r.get("task_id")}
    n_p = sum(int(all_ev[t["task_id"]]["r0_pass"]) for t in target_tasks if t["task_id"] in all_ev)
    print(
        f"[13_weak_e2e] Holdout-200 Qwen C0 Summary: Pass@1={n_p}/{len(target_tasks)} "
        f"({100.0 * n_p / max(1, len(target_tasks)):.2f}%) | Failed={len(target_tasks) - n_p}"
    )


# ==============================================================================
# Mode 2: Collect Multi-Round Trajectories from Failing Qwen C0
# ==============================================================================


def run_collect(args: argparse.Namespace) -> None:
    split = args.split
    paths = get_weak_split_paths(split)
    paths["out_dir"].mkdir(parents=True, exist_ok=True)

    config = load_model_config(args.model, thinking="disabled")
    model_tag = config.alias
    traj_path = paths["out_dir"] / f"trajectories_{model_tag}.jsonl"

    tasks = load_tasks(split)
    task_map = {t["task_id"]: t for t in tasks}
    raw_map = {
        str(r["task_id"]): r
        for r in load_jsonl(paths["raw_c0"])
        if r.get("task_id") and (r.get("extracted_code") or "").strip()
    }
    ev_map = {
        str(r["task_id"]): r
        for r in load_jsonl(paths["eval_c0"])
        if r.get("task_id") and "r0_pass" in r
    }
    diag_map = (
        {str(r["task_id"]): r for r in load_jsonl(paths["r0_diag"]) if r.get("task_id")}
        if paths["r0_diag"].exists()
        else {}
    )

    existing = load_trajectory_index(traj_path)
    write_lock = threading.Lock()

    def _persist(rec: dict[str, Any]) -> None:
        key = (str(rec["task_id"]), int(rec["round_idx"]))
        with write_lock:
            if key in existing:
                return
            append_jsonl_record(traj_path, rec)
            existing[key] = rec

    all_ids = [t["task_id"] for t in tasks if t["task_id"] in raw_map and t["task_id"] in ev_map]
    failed_ids = [tid for tid in all_ids if int(ev_map[tid]["r0_pass"]) == 0]
    target_failed = failed_ids[: args.limit] if args.limit else failed_ids
    init_ids = target_failed if args.limit else all_ids

    for tid in init_ids:
        if (tid, 0) not in existing:
            r0 = build_r0_record(
                split=f"qwen_c0_{split}",
                model_tag=model_tag,
                task_id=tid,
                c0_rec=raw_map[tid],
                ev0_rec=ev_map[tid],
                r0_diag_rec=diag_map.get(tid),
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
        f"[13_weak_e2e] Collect qwen_c0_{split}/{model_tag} | MaxRounds={args.max_rounds} | "
        f"Failed C0={len(target_failed)} | Done={len(target_failed) - len(pending)} | Pending={len(pending)}"
    )

    stats_lock = threading.Lock()
    calls = passes = tokens = errors = 0
    cost_sum = 0.0

    def _run_one(tid: str) -> None:
        nonlocal calls, passes, tokens, errors, cost_sum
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
                    model_name=config.model_name,
                    messages=messages,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    thinking=config.thinking,
                )
            except Exception as exc:  # noqa: BLE001
                with stats_lock:
                    errors += 1
                tqdm.write(f"[Error] {tid} r={r_idx} API failed: {exc}")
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
            cost_usd = compute_usd_cost(config.alias, res.prompt_tokens, res.completion_tokens)
            rec = {
                "task_id": tid,
                "split": f"qwen_c0_{split}",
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
            for fut in tqdm(as_completed(futs), total=len(futs), desc=f"Weak-Start {split}/{model_tag}"):
                fut.result()

    print(
        f"[13_weak_e2e] Done {split}/{model_tag}: calls={calls}, new_passes={passes}, "
        f"tokens={tokens:,}, cost=${cost_sum:.4f}, errors={errors}"
    )
    S11._print_trajectory_summary(f"qwen_c0_{split}", model_tag, all_ids, existing, args.max_rounds)


# ==============================================================================
# Mode 3: Export Wide & Step Tables
# ==============================================================================


def run_export(args: argparse.Namespace) -> None:
    split = args.split
    paths = get_weak_split_paths(split)
    out_dir = paths["out_dir"]
    tasks = load_tasks(split)
    ordered_ids = [t["task_id"] for t in tasks]

    static_map: dict[str, dict[str, Any]] = {}
    if paths["static_csv"].exists():
        static_map = pd.read_csv(paths["static_csv"]).set_index("task_id").to_dict(orient="index")

    q_idx = load_trajectory_index(out_dir / "trajectories_qwen.jsonl")
    d_idx = load_trajectory_index(out_dir / "trajectories_deepseek.jsonl")
    max_rounds = args.max_rounds

    task_rows: list[dict[str, Any]] = []
    step_rows: list[dict[str, Any]] = []

    for tid in ordered_ids:
        if (tid, 0) not in q_idx or (tid, 0) not in d_idx:
            continue
        r0 = q_idx[(tid, 0)]
        r0_pass = int(r0["passed"])
        st = static_map.get(tid, {})

        row: dict[str, Any] = {
            "task_id": tid,
            "split": f"qwen_c0_{split}",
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
            rounds_used = tot_tok = tot_ptok = tot_ctok = 0
            tot_usd = tot_lat = tot_ev = 0.0
            for r in range(1, max_rounds + 1):
                rec = idx.get((tid, r))
                if rec is not None and r0_pass == 0:
                    r_pass = int(rec["passed"])
                    if r_pass == 1 and cum_pass == 0:
                        pass_round = r
                    cum_pass = max(cum_pass, r_pass)
                    rounds_used += 1
                    tot_ptok += int(rec["prompt_tokens"])
                    tot_ctok += int(rec["completion_tokens"])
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
                        "split": f"qwen_c0_{split}",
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
    ds_df.to_csv(out_dir / f"dataset_qwen_c0_{split}.csv", index=False, encoding="utf-8-sig")
    st_df.to_csv(out_dir / f"steps_qwen_c0_{split}.csv", index=False, encoding="utf-8-sig")
    n = len(ds_df)
    print(
        f"[13_weak_e2e] Exported qwen_c0_{split}: n={n}, failed_C0={int(ds_df['needs_repair'].sum())}, "
        f"steps={len(st_df)}\n"
        f"  Pass@1 (T=4): Qwen-C0={int(ds_df['r0_pass'].sum())}/{n} ({100*ds_df['r0_pass'].mean():.2f}%) | "
        f"Full-Weak(Qwen T=4)={int(ds_df['qwen_final_pass'].sum())}/{n} ({100*ds_df['qwen_final_pass'].mean():.2f}%) | "
        f"Weak-C0+Always-DS={int(ds_df['deepseek_final_pass'].sum())}/{n} ({100*ds_df['deepseek_final_pass'].mean():.2f}%)\n"
        f"  Breakdown: Regret={int(ds_df['y_regret_t4'].sum())}, Dual-Fail={int(ds_df['is_dual_fail_t4'].sum())}, "
        f"Both={int(ds_df['is_both_pass_t4'].sum())}, Qwen-Only={int(ds_df['is_qwen_only_t4'].sum())}"
    )


# ==============================================================================
# Mode 4: Full Weak-Start vs Full-Strong Analysis & Plots
# ==============================================================================


def _load_weak_split_data(split: str) -> dict[str, Any]:
    sdir = MULTIROUND_DATA_ROOT / f"qwen_c0_{split}"
    ds_df = pd.read_csv(sdir / f"dataset_qwen_c0_{split}.csv")
    st_df = pd.read_csv(sdir / f"steps_qwen_c0_{split}.csv")

    def _idx(p: Path) -> dict[str, dict[int, dict[str, Any]]]:
        out: dict[str, dict[int, dict[str, Any]]] = {}
        for r in load_jsonl(p):
            out.setdefault(str(r["task_id"]), {})[int(r["round_idx"])] = r
        return out

    return {
        "split": split,
        "ds_df": ds_df,
        "st_df": st_df,
        "q_traj": _idx(sdir / "trajectories_qwen.jsonl"),
        "d_traj": _idx(sdir / "trajectories_deepseek.jsonl"),
    }


def _load_full_strong_control(split: str, large_price_mult: float = 1.0) -> tuple[dict[str, Any], dict[str, Any]]:
    """Load the exact Full-Strong (DeepSeek C0 + DeepSeek T=4) and DeepSeek C0 controls."""
    sdata = S12.load_split_data(split)
    # Reprice DeepSeek C0 too under cost-ratio sweep so Total E2E USD/1k reflects exact large_price_mult!
    ds_df = sdata["ds_df"]
    d_traj = sdata["d_traj"]
    n = len(ds_df)

    def _eval_full_strong(run_repair: bool) -> dict[str, Any]:
        pass_vec = np.zeros(n, dtype=int)
        pass_by_r = np.zeros((5, n), dtype=int)
        tot_tok = np.zeros(n, dtype=float)
        rep_tok = np.zeros(n, dtype=float)
        tot_usd = np.zeros(n, dtype=float)
        rep_usd = np.zeros(n, dtype=float)
        tot_lat = np.zeros(n, dtype=float)
        d_calls = 0
        d_dualfail_calls = 0
        for idx, row in ds_df.iterrows():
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
                    d_dualfail_calls += 1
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
            "dual_fail_waste_rate_pct": 100.0 * d_dualfail_calls / max(1, d_calls),
            "dual_fail_interception_rate_pct": 0.0 if run_repair else 100.0,
            "qwen_calls": 0,
            "deepseek_calls": n + d_calls,  # includes DeepSeek C0 calls!
            "early_stop_tasks": 0,
            "large_route_pct": 100.0 if run_repair else 0.0,
        }

    return _eval_full_strong(False), _eval_full_strong(True)


def _format_e2e_row(
    split: str,
    group: str,
    strategy: str,
    ev: dict[str, Any],
    ev_full_weak: dict[str, Any],
    ev_full_strong: dict[str, Any],
    rand_info: dict[str, float] | None,
    c0_model: str = "qwen",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    p_vs_fw, _, _ = mcnemar_exact(ev_full_weak["pass_vec"], ev["pass_vec"])
    p_vs_fs, _, _ = mcnemar_exact(ev_full_strong["pass_vec"], ev["pass_vec"])
    fs_tot = ev_full_strong["total_usd_per_1k"]
    tot_saving = 100.0 * (1.0 - ev["total_usd_per_1k"] / fs_tot) if fs_tot > 1e-9 else 0.0
    tot_eff = ev["pass_at_1_pct"] / max(1e-9, ev["total_usd_per_1k"])
    pr = ev["pass_by_round_pct"]
    row = {
        "split": split,
        "c0_model": c0_model,
        "group": group,
        "strategy": strategy,
        "n_tasks": ev["n_tasks"],
        "passed_tasks": ev["passed_tasks"],
        "pass_at_1_pct": round(ev["pass_at_1_pct"], 2),
        "r0_pass_pct": round(pr[0], 2),
        "r1_pass_pct": round(pr[1], 2),
        "r2_pass_pct": round(pr[2], 2),
        "r3_pass_pct": round(pr[3], 2),
        "r4_pass_pct": round(pr[4], 2),
        "delta_vs_full_strong_pp": round(ev["pass_at_1_pct"] - ev_full_strong["pass_at_1_pct"], 2),
        "mcnemar_p_vs_full_strong": round(p_vs_fs, 6),
        "mcnemar_p_vs_full_weak": round(p_vs_fw, 6),
        "delta_vs_random_pp": round(rand_info["delta_vs_random_pp"], 2) if rand_info else 0.0,
        "avg_tokens_per_task": round(ev["avg_tokens_per_task"], 1),
        "total_usd_per_1k": round(ev["total_usd_per_1k"], 2),
        "repair_usd_per_1k": round(ev["repair_usd_per_1k"], 2),
        "total_cost_saving_vs_full_strong_pct": round(tot_saving, 2),
        "e2e_efficiency_score": round(tot_eff, 2),
        "avg_latency_sec": round(ev["avg_latency_sec"], 2),
        "dual_fail_waste_rate_pct": round(ev["dual_fail_waste_rate_pct"], 2),
        "dual_fail_interception_rate_pct": round(ev["dual_fail_interception_rate_pct"], 2),
        "qwen_calls": ev["qwen_calls"],
        "deepseek_calls": ev["deepseek_calls"],
        "early_stop_tasks": ev["early_stop_tasks"],
        "large_route_pct": round(ev["large_route_pct"], 1),
    }
    if extra:
        row.update(extra)
    return row


def run_analyze(args: argparse.Namespace) -> None:
    E2E_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    hard_w = _load_weak_split_data("hard148")
    hold_w = _load_weak_split_data("holdout200")

    fs_controls = {
        "hard148": _load_full_strong_control("hard148"),
        "holdout200": _load_full_strong_control("holdout200"),
    }

    # Per-round curves comparing Full-Weak, Weak-C0+Always-DS, and Full-Strong
    pr_rows: list[dict[str, Any]] = []
    w_bounds: dict[str, dict[str, dict[str, Any]]] = {}
    for sname, sdata in (("hard148", hard_w), ("holdout200", hold_w)):
        ev_wc0 = simulate_multiround_policy(sdata, None, mode="c0_only")
        ev_fw = simulate_multiround_policy(sdata, None, mode="always_qwen")
        ev_w_ds = simulate_multiround_policy(sdata, None, mode="always_deepseek")
        ev_rule = simulate_multiround_policy(sdata, None, mode="zeroshot_rule")
        w_bounds[sname] = {"wc0": ev_wc0, "fw": ev_fw, "w_ds": ev_w_ds, "rule": ev_rule}

        _, ev_fs = fs_controls[sname]
        for r in range(5):
            pr_rows.append(
                {
                    "split": sname,
                    "round_idx": r,
                    "full_weak_pass_pct": round(ev_fw["pass_by_round_pct"][r], 2),
                    "weak_c0_always_ds_pass_pct": round(ev_w_ds["pass_by_round_pct"][r], 2),
                    "full_strong_pass_pct": round(ev_fs["pass_by_round_pct"][r], 2),
                    "gap_weak_ds_minus_full_weak_pp": round(
                        ev_w_ds["pass_by_round_pct"][r] - ev_fw["pass_by_round_pct"][r], 2
                    ),
                    "gap_full_strong_minus_full_weak_pp": round(
                        ev_fs["pass_by_round_pct"][r] - ev_fw["pass_by_round_pct"][r], 2
                    ),
                }
            )
    pr_df = pd.DataFrame(pr_rows)
    pr_df.to_csv(E2E_RESULTS_DIR / "weak_start_per_round_curves.csv", index=False, encoding="utf-8-sig")

    # Calibrate utility_fix_val_usd = 2.0x marginal DS-over-Qwen fix cost on Hard-148 (~$0.15/fix)
    # strictly from Hard-148 boundaries (zero Holdout peeking), matching Stage 12's 2.0x convention.
    wb_h = w_bounds["hard148"]
    delta_fixes_h = max(1, wb_h["w_ds"]["passed_tasks"] - wb_h["fw"]["passed_tasks"])
    delta_usd_h = ((wb_h["w_ds"]["repair_usd_per_1k"] - wb_h["fw"]["repair_usd_per_1k"]) / 1000.0) * wb_h["fw"]["n_tasks"]
    v_fix_weak = round(2.0 * (delta_usd_h / delta_fixes_h), 4)
    print(f"[13_weak_e2e] Hard-148 calibrated utility V_fix = ${v_fix_weak:.4f}/fix (2.0x marginal DS fix cost)")

    # Train & evaluate Weak-Start Regret routers (Hard Nested-CV + Holdout Frozen Transfer)
    reg_pure_lr = evaluate_router_hard_and_holdout(
        hard_w, hold_w, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="pure_routing", utility_fix_val_usd=v_fix_weak, seed=args.seed
    )
    reg_pure_dt2 = evaluate_router_hard_and_holdout(
        hard_w, hold_w, target_mode="regret", feature_set="ci_progress", arch="dt2", policy_mode="pure_routing", utility_fix_val_usd=v_fix_weak, seed=args.seed
    )
    reg_pure_rf2 = evaluate_router_hard_and_holdout(
        hard_w, hold_w, target_mode="regret", feature_set="ci_progress", arch="rf2", policy_mode="pure_routing", utility_fix_val_usd=v_fix_weak, seed=args.seed
    )
    reg_casc_lr = evaluate_router_hard_and_holdout(
        hard_w, hold_w, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_weak, seed=args.seed
    )
    reg_casc_dt2 = evaluate_router_hard_and_holdout(
        hard_w, hold_w, target_mode="regret", feature_set="ci_progress", arch="dt2", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_weak, seed=args.seed
    )
    leg_casc_lr = evaluate_router_hard_and_holdout(
        hard_w, hold_w, target_mode="legacy_small_pass", feature_set="ci_progress", arch="lr", policy_mode="gated_cascade", utility_fix_val_usd=v_fix_weak, seed=args.seed
    )
    leg_pure_lr = evaluate_router_hard_and_holdout(
        hard_w, hold_w, target_mode="legacy_small_pass", feature_set="ci_progress", arch="lr", policy_mode="pure_routing", utility_fix_val_usd=v_fix_weak, seed=args.seed
    )

    online_hat = run_online_drift_streaming(
        hard_w, hold_w, init_tau_e=reg_casc_dt2["frozen_tau_e"], init_tau_s=reg_casc_dt2["frozen_tau_s"], method="hat", policy_mode="gated_cascade"
    )
    online_roll = run_online_drift_streaming(
        hard_w, hold_w, init_tau_e=reg_casc_lr["frozen_tau_e"], init_tau_s=reg_casc_lr["frozen_tau_s"], method="rolling_calib", policy_mode="gated_cascade"
    )

    # Export frozen Weak-Start L2-LR Regret-Gated Cascade artifact for live validation
    art_path = E2E_RESULTS_DIR / "weak_start_best_router_artifact.json"
    export_router_artifact(
        out_path=art_path,
        artifact_name="weak_start_regret_gated_cascade_lr",
        arch="lr",
        clf=reg_casc_lr["frozen_clf"],
        feature_names=reg_casc_lr["feature_names"],
        policy_mode="gated_cascade",
        tau_escalate=reg_casc_lr["frozen_tau_e"],
        tau_stop=reg_casc_lr["frozen_tau_s"],
        qwen_probe_rounds=1,
        max_rounds=4,
    )

    # Build main Weak-Start vs Full-Strong Summary Table
    summary_rows: list[dict[str, Any]] = []
    for sname, sdata in (("hard148", hard_w), ("holdout200", hold_w)):
        ev_sc0, ev_fs = fs_controls[sname]
        wb = w_bounds[sname]
        ev_k = "hard_ev" if sname == "hard148" else "hold_ev"

        # 0. Full-Strong Control (全程强模型对照!)
        summary_rows.append(_format_e2e_row(sname, "0. Full-Strong Control", "Strong-C0 Only (DeepSeek C0)", ev_sc0, wb["fw"], ev_fs, None, c0_model="deepseek"))
        summary_rows.append(_format_e2e_row(sname, "0. Full-Strong Control", "Full-Strong (DeepSeek C0 + DeepSeek T=4)", ev_fs, wb["fw"], ev_fs, None, c0_model="deepseek"))

        # 1. Weak-Start Static Boundaries
        summary_rows.append(_format_e2e_row(sname, "1. Weak-Start Boundary", "Weak-C0 Only (Qwen C0)", wb["wc0"], wb["fw"], ev_fs, None))
        summary_rows.append(_format_e2e_row(sname, "1. Weak-Start Boundary", "Full-Weak (Qwen C0 + Qwen T=4)", wb["fw"], wb["fw"], ev_fs, None))
        summary_rows.append(_format_e2e_row(sname, "1. Weak-Start Boundary", "Weak-C0 + Always-Strong Repair (Qwen C0 + DS T=4)", wb["w_ds"], wb["fw"], ev_fs, None))

        # 2. Matched-Ratio Random Control (matched to Weak-Start Regret-Gated Cascade)
        ref_casc = reg_casc_lr[ev_k]
        r_ctrl = matched_ratio_random_eval(sdata, ref_casc, mode="gated_cascade", n_runs=args.mc_runs, seed=2026)
        rand_synth = {
            **ref_casc,
            "passed_tasks": round(r_ctrl["rand_pass_mean_pct"] * ref_casc["n_tasks"] / 100.0, 1),
            "pass_at_1_pct": r_ctrl["rand_pass_mean_pct"],
            "repair_usd_per_1k": r_ctrl["rand_repair_usd_1k"],
            "total_usd_per_1k": wb["wc0"]["total_usd_per_1k"] + r_ctrl["rand_repair_usd_1k"],
        }
        summary_rows.append(_format_e2e_row(sname, "2. Statistical Control", f"Weak-Start Matched-Ratio Random (1000x MC, @{ref_casc['large_route_pct']:.0f}% Large)", rand_synth, wb["fw"], ev_fs, {"delta_vs_random_pp": 0.0}))

        # 3. Zero-Shot Rule
        r_rule = matched_ratio_random_eval(sdata, wb["rule"], mode="pure_routing", n_runs=args.mc_runs, seed=2027)
        summary_rows.append(_format_e2e_row(sname, "3. Zero-Shot Rule", "Weak-Start Zero-Shot CI-Progress Rule", wb["rule"], wb["fw"], ev_fs, r_rule))

        # 4. Regret Supervised Routing
        for lbl, robj in [
            ("Weak-Start Regret-Router (Table 7, L2-LR)", reg_pure_lr),
            ("Weak-Start Regret-Router (Table 7, Shallow DT d=2)", reg_pure_dt2),
            ("Weak-Start Regret-Router (Table 7, Shallow RF d=2)", reg_pure_rf2),
        ]:
            ev_m = robj[ev_k]
            r_m = matched_ratio_random_eval(sdata, ev_m, mode="pure_routing", n_runs=args.mc_runs, seed=2028)
            summary_rows.append(_format_e2e_row(sname, "4. Regret Supervised Routing", lbl, ev_m, wb["fw"], ev_fs, r_m))

        # 5. Online Drift-Adaptive (Holdout streaming)
        if sname == "holdout200":
            for lbl, om in [
                ("Weak-Start Online HAT (Streaming)", online_hat),
                ("Weak-Start Online Rolling-Calibration (Streaming)", online_roll),
            ]:
                r_o = matched_ratio_random_eval(sdata, om["ev"], mode="gated_cascade", n_runs=args.mc_runs, seed=2029)
                summary_rows.append(_format_e2e_row(sname, "5. Online Drift-Adaptive", lbl, om["ev"], wb["fw"], ev_fs, r_o))

        # 6. Regret-Gated Multi-Round Cascade
        summary_rows.append(_format_e2e_row(sname, "6. Regret-Gated Cascade", "Weak-Start Regret-Gated Cascade (L2-LR)", ref_casc, wb["fw"], ev_fs, r_ctrl))

    sum_df = pd.DataFrame(summary_rows)
    sum_df.to_csv(E2E_RESULTS_DIR / "weak_start_vs_full_strong_summary.csv", index=False, encoding="utf-8-sig")

    # Table 7 vs Legacy Ablation under Weak-Start
    abl_rows: list[dict[str, Any]] = []
    for mkey, mshort, t7_obj, leg_obj in [
        ("pure_routing", "Pure (LR)", reg_pure_lr, leg_pure_lr),
        ("gated_cascade", "Cascade (LR)", reg_casc_lr, leg_casc_lr),
    ]:
        for tlbl, obj in [("Table 7 Regret (Dual-Fail→0)", t7_obj), ("Legacy P(Small Pass)", leg_obj)]:
            for sname, sdata in (("hard148", hard_w), ("holdout200", hold_w)):
                _, ev_fs = fs_controls[sname]
                wb = w_bounds[sname]
                ev_m = obj["hard_ev"] if sname == "hard148" else obj["hold_ev"]
                auc_m = obj["hard_oof_auc"] if sname == "hard148" else obj["hold_regret_auc"]
                r_m = matched_ratio_random_eval(sdata, ev_m, mode=mkey, n_runs=args.mc_runs, seed=2030)
                abl_rows.append(
                    _format_e2e_row(
                        sname,
                        mshort,
                        f"{tlbl} [{mshort}]",
                        ev_m,
                        wb["fw"],
                        ev_fs,
                        r_m,
                        extra={"target_label": tlbl, "regret_auc": round(auc_m, 4)},
                    )
                )
    pd.DataFrame(abl_rows).to_csv(E2E_RESULTS_DIR / "weak_start_table7_vs_legacy.csv", index=False, encoding="utf-8-sig")

    # Cost-Ratio Sensitivity Sweep (3.4:1, 8:1, 20:1) comparing Total E2E Cost vs Full-Strong!
    cost_rows: list[dict[str, Any]] = []
    for r_lbl, l_mult in [
        ("3.4:1 (Current API)", 1.0),
        ("8:1 (AdaptEvolve 4B/32B)", 8.0 / 3.4),
        ("20:1 (Fast vs Reasoning)", 20.0 / 3.4),
    ]:
        for sname, sdata in (("hard148", hard_w), ("holdout200", hold_w)):
            _, ev_fs_c = _load_full_strong_control(sname, large_price_mult=l_mult)
            ev_fw_c = simulate_multiround_policy(sdata, None, mode="always_qwen", large_price_mult=l_mult)
            ev_wds_c = simulate_multiround_policy(sdata, None, mode="always_deepseek", large_price_mult=l_mult)
            sc_c = reg_casc_lr["oof_score_map"] if sname == "hard148" else reg_casc_lr["hold_score_map"]
            ev_rc_c = simulate_multiround_policy(
                sdata, sc_c, mode="gated_cascade", tau_escalate=reg_casc_lr["frozen_tau_e"], tau_stop=reg_casc_lr["frozen_tau_s"], qwen_probe_rounds=1, large_price_mult=l_mult
            )
            for st_lbl, ev_o, c0_m in [
                ("Full-Strong (DS C0 + DS T=4)", ev_fs_c, "deepseek"),
                ("Full-Weak (Qwen C0 + Qwen T=4)", ev_fw_c, "qwen"),
                ("Weak-C0 + Always-Strong Repair", ev_wds_c, "qwen"),
                ("Weak-Start Regret-Gated Cascade", ev_rc_c, "qwen"),
            ]:
                cost_rows.append(_format_e2e_row(sname, r_lbl, st_lbl, ev_o, ev_fw_c, ev_fs_c, None, c0_model=c0_m, extra={"cost_ratio_regime": r_lbl}))
    pd.DataFrame(cost_rows).to_csv(E2E_RESULTS_DIR / "weak_start_cost_ratio_sensitivity.csv", index=False, encoding="utf-8-sig")

    # Figures
    _plot_e2e_curves(pr_df, E2E_RESULTS_DIR / "fig_e2e_1_pass_curves_vs_full_strong.png")
    band_h = compute_random_pareto_band(hard_w, n_runs=args.mc_runs, seed=2026)
    band_o = compute_random_pareto_band(hold_w, n_runs=args.mc_runs, seed=2027)
    band_h["total_usd_1k_mean"] = w_bounds["hard148"]["wc0"]["total_usd_per_1k"] + band_h["repair_usd_1k_mean"]
    band_o["total_usd_1k_mean"] = w_bounds["holdout200"]["wc0"]["total_usd_per_1k"] + band_o["repair_usd_1k_mean"]
    _plot_e2e_pareto(sum_df, band_h, band_o, E2E_RESULTS_DIR / "fig_e2e_2_total_cost_pareto_vs_full_strong.png")

    # Optional Live vs Offline vs Full-Strong validation
    live_path = args.live_jsonl or (MULTIROUND_DATA_ROOT / "qwen_c0_holdout200" / "live_routed_weak_start_regret_gated_cascade_lr.jsonl")
    if live_path.exists():
        live_df = _eval_weak_live(hold_w, live_path, reg_casc_lr["hold_ev"], w_bounds["holdout200"]["fw"], fs_controls["holdout200"][1])
        live_df.to_csv(E2E_RESULTS_DIR / "weak_start_live_vs_offline.csv", index=False, encoding="utf-8-sig")
        _plot_e2e_live(live_df, E2E_RESULTS_DIR / "fig_e2e_3_live_vs_full_strong.png")
        print("\n[13_weak_e2e] Holdout-200 Live Weak-Start E2E vs Offline vs Full-Strong:")
        print(
            live_df[
                ["strategy", "pass_at_1_pct", "total_usd_per_1k", "total_cost_saving_vs_full_strong_pct", "e2e_efficiency_score", "dual_fail_interception_rate_pct", "mcnemar_p_vs_full_strong"]
            ].to_string(index=False)
        )

    print("\n[13_weak_e2e] Weak-Start vs Full-Strong End-to-End Summary:")
    print(
        sum_df[
            [
                "split",
                "group",
                "strategy",
                "pass_at_1_pct",
                "delta_vs_full_strong_pp",
                "total_usd_per_1k",
                "total_cost_saving_vs_full_strong_pct",
                "e2e_efficiency_score",
                "dual_fail_interception_rate_pct",
            ]
        ].to_string(index=False)
    )


def _eval_weak_live(
    hold_w: dict[str, Any],
    live_jsonl: Path,
    offline_ev: dict[str, Any],
    ev_fw: dict[str, Any],
    ev_fs: dict[str, Any],
) -> pd.DataFrame:
    ds_df = hold_w["ds_df"]
    by_tid: dict[str, list[dict[str, Any]]] = {}
    for r in load_jsonl(live_jsonl):
        by_tid.setdefault(str(r["task_id"]), []).append(r)

    n = len(ds_df)
    pass_vec = np.zeros(n, dtype=int)
    pass_by_r = np.zeros((5, n), dtype=int)
    tot_tok = np.zeros(n, dtype=float)
    tot_usd = np.zeros(n, dtype=float)
    rep_usd = np.zeros(n, dtype=float)
    tot_lat = np.zeros(n, dtype=float)
    q_calls = d_calls = d_df_calls = stop_cnt = 0
    d_used = np.zeros(n, dtype=int)
    df_vec = ds_df["is_dual_fail_t4"].astype(int).values

    for idx, row in ds_df.iterrows():
        tid = str(row["task_id"])
        recs = sorted(by_tid.get(tid, []), key=lambda x: int(x["round_idx"]))
        solved_r = -1
        for rec in recs:
            r_i = int(rec["round_idx"])
            tot_tok[idx] += float(rec.get("total_tokens", 0))
            usd = float(rec.get("cost_usd", 0.0))
            tot_usd[idx] += usd
            tot_lat[idx] += float(rec.get("latency_sec", 0.0)) + float(rec.get("eval_sec", 0.0))
            if r_i >= 1:
                rep_usd[idx] += usd
                mdl = str(rec.get("round_model_alias", ""))
                if mdl == "qwen":
                    q_calls += 1
                elif mdl == "deepseek":
                    d_calls += 1
                    d_used[idx] = 1
                    if df_vec[idx] == 1:
                        d_df_calls += 1
                elif rec.get("router_action") == "early_stop_dualfail":
                    stop_cnt += 1
            if int(rec.get("passed", 0)) == 1 and solved_r < 0:
                solved_r = r_i
        if solved_r >= 0:
            pass_vec[idx] = 1
            pass_by_r[solved_r:, idx] = 1

    live_ev = {
        "n_tasks": n,
        "passed_tasks": int(pass_vec.sum()),
        "pass_at_1_pct": 100.0 * float(pass_vec.mean()),
        "pass_vec": pass_vec,
        "pass_by_round_pct": [100.0 * float(pass_by_r[r].mean()) for r in range(5)],
        "avg_tokens_per_task": float(tot_tok.mean()),
        "total_usd_per_1k": 1000.0 * float(tot_usd.mean()),
        "repair_usd_per_1k": 1000.0 * float(rep_usd.mean()),
        "avg_latency_sec": float(tot_lat.mean()),
        "dual_fail_waste_rate_pct": 100.0 * d_df_calls / max(1, d_calls),
        "dual_fail_interception_rate_pct": 100.0 * float(np.sum((df_vec == 1) & (d_used == 0))) / max(1, int(df_vec.sum())),
        "qwen_calls": q_calls,
        "deepseek_calls": d_calls,
        "early_stop_tasks": stop_cnt,
        "large_route_pct": 100.0 * float(d_used.sum()) / max(1, int(ds_df["needs_repair"].sum())),
    }
    p_lo, b_lo, c_lo = mcnemar_exact(offline_ev["pass_vec"], live_ev["pass_vec"])
    return pd.DataFrame(
        [
            _format_e2e_row("holdout200", "Full-Strong Control", "Full-Strong (DeepSeek C0 + DeepSeek T=4)", ev_fs, ev_fw, ev_fs, None, c0_model="deepseek"),
            _format_e2e_row("holdout200", "Offline Sim", "Weak-Start Regret-Gated Cascade (Offline Sim)", offline_ev, ev_fw, ev_fs, None, extra={"mcnemar_p_live_vs_offline": round(p_lo, 6)}),
            _format_e2e_row("holdout200", "Live End-to-End", "Weak-Start Regret-Gated Cascade (Live Hybrid API)", live_ev, ev_fw, ev_fs, None, extra={"mcnemar_p_live_vs_offline": round(p_lo, 6), "discordant_live_gain": b_lo, "discordant_offline_gain": c_lo}),
        ]
    )


def _plot_e2e_curves(pr_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.8))
    for ax, split, title in zip(
        axes,
        ["hard148", "holdout200"],
        ["BigCodeBench-Hard (n=148)", "Disjoint Holdout-200 (n=200)"],
        strict=True,
    ):
        sub = pr_df[pr_df["split"] == split].sort_values("round_idx")
        r = sub["round_idx"].values
        ax.plot(r, sub["full_weak_pass_pct"], marker="o", lw=2.3, color="#2A9D8F", label="Full-Weak (Qwen C0 + Qwen T=4)")
        ax.plot(r, sub["weak_c0_always_ds_pass_pct"], marker="^", lw=2.3, color="#457B9D", label="Weak-C0 + Strong Repair (Qwen C0 + DS T=4)")
        ax.plot(r, sub["full_strong_pass_pct"], marker="s", lw=2.3, ls="--", color="#E76F51", label="Full-Strong Control (DS C0 + DS T=4)")
        for i in [0, 4]:
            ax.annotate(f"{sub['full_strong_pass_pct'].iloc[i]:.1f}%", (r[i], sub["full_strong_pass_pct"].iloc[i]), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.3, color="#C4452B", fontweight="bold")
            ax.annotate(f"{sub['full_weak_pass_pct'].iloc[i]:.1f}%", (r[i], sub["full_weak_pass_pct"].iloc[i]), textcoords="offset points", xytext=(0, -13), ha="center", fontsize=8.3, color="#1E7B70")
        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Repair Round $r$ ($r=0$: Initial Draft C0)")
        ax.set_ylabel("Cumulative Pass@1 (%)")
        ax.set_xticks([0, 1, 2, 3, 4])
        ax.legend(loc="lower right", fontsize=8.0)
    fig.suptitle("Weak-Start (Qwen C0) vs. Full-Strong Control (DeepSeek C0) Multi-Round Pass@1 Curves", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def _plot_e2e_pareto(sum_df: pd.DataFrame, band_h: pd.DataFrame, band_o: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 2, figsize=(13.4, 5.2))
    palette = {
        "0. Full-Strong Control": "#E76F51",
        "1. Weak-Start Boundary": "#2A9D8F",
        "3. Zero-Shot Rule": "#E9C46A",
        "4. Regret Supervised Routing": "#264653",
        "5. Online Drift-Adaptive": "#8338EC",
        "6. Regret-Gated Cascade": "#E63946",
    }
    markers = {
        "0. Full-Strong Control": "X",
        "1. Weak-Start Boundary": "o",
        "3. Zero-Shot Rule": "^",
        "4. Regret Supervised Routing": "D",
        "5. Online Drift-Adaptive": "P",
        "6. Regret-Gated Cascade": "*",
    }
    for ax, split, band, title in zip(
        axes,
        ["hard148", "holdout200"],
        [band_h, band_o],
        ["Hard-148 Total E2E Cost–Accuracy Pareto", "Holdout-200 Total E2E Cost–Accuracy Pareto"],
        strict=True,
    ):
        ax.plot(band["total_usd_1k_mean"], band["pass_mean_pct"], ls="--", color="#6C757D", lw=1.7, label="Weak-Start Random (1000x Mean)")
        ax.fill_between(band["total_usd_1k_mean"], band["pass_ci95_low_pct"], band["pass_ci95_high_pct"], color="#ADB5BD", alpha=0.25, label="Random 95% CI")
        sub = sum_df[(sum_df["split"] == split) & (~sum_df["strategy"].str.contains("Only")) & (sum_df["group"] != "2. Statistical Control")]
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
                s=220 if mk in {"*", "X"} else 95,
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
                .replace("Weak-Start Regret-Router (Table 7, ", "Regret-")
                .replace("Weak-Start Regret-Gated Cascade (L2-LR)", "Weak-Start Cascade")
                .replace("Weak-Start Online Rolling-Calibration (Streaming)", "Online Rolling")
                .replace("Weak-Start Online HAT (Streaming)", "Online HAT")
                .rstrip(")")
            )
            ax.annotate(short, (row["total_usd_per_1k"], row["pass_at_1_pct"]), textcoords="offset points", xytext=(6, 4), fontsize=7.6)
        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Total End-to-End Cost Including C0 (USD per 1k tasks)")
        ax.set_ylabel("Pass@1 (%)")
        ax.legend(loc="lower right", fontsize=7.5)
    fig.suptitle("End-to-End Weak-Start Adaptive Routing vs. Full-Strong Control (Total Cost Including C0)", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def _plot_e2e_live(live_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.4))
    labels = ["Full-Strong\n(DS C0+T=4)", "Weak-Start\n(Offline Sim)", "Weak-Start\n(Live Hybrid API)"]
    colors = ["#E76F51", "#457B9D", "#2A9D8F"]
    for col, title, ax in [
        ("pass_at_1_pct", "Holdout-200 Pass@1 (%)", axes[0]),
        ("total_usd_per_1k", "Total E2E Cost Incl. C0 (USD/1k)", axes[1]),
        ("e2e_efficiency_score", "E2E Efficiency (Pass@1 / Total USD)", axes[2]),
    ]:
        vals = live_df[col].values
        bars = ax.bar(labels, vals, color=colors, width=0.52, edgecolor="black", lw=0.7)
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + 0.02 * max(1.0, float(np.max(vals))), f"{h:.2f}", ha="center", va="bottom", fontweight="bold")
        ax.set_title(title, fontweight="bold")
    fig.suptitle("Holdout-200 End-to-End Validation: Weak-Start Live Hybrid Routing vs. Full-Strong Control", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


# ==============================================================================
# Mode 5: Live End-to-End Weak-Start Hybrid Execution on Holdout-200
# ==============================================================================


def run_live_routed(args: argparse.Namespace) -> None:
    split = args.split
    art_path = args.router_artifact or (E2E_RESULTS_DIR / "weak_start_best_router_artifact.json")
    artifact = json.loads(art_path.read_text(encoding="utf-8"))
    paths = get_weak_split_paths(split)
    out_dir = paths["out_dir"]
    route_tag = sanitize_model_tag(artifact.get("artifact_name", "weak_start_live"))
    out_path = out_dir / f"live_routed_{route_tag}.jsonl"

    qwen_cfg = load_model_config("qwen", thinking="disabled")
    ds_cfg = load_model_config("deepseek", thinking="disabled")

    tasks = load_tasks(split)
    task_map = {t["task_id"]: t for t in tasks}
    raw_map = {str(r["task_id"]): r for r in load_jsonl(paths["raw_c0"]) if r.get("task_id")}
    ev_map = {str(r["task_id"]): r for r in load_jsonl(paths["eval_c0"]) if r.get("task_id")}
    diag_map = {str(r["task_id"]): r for r in load_jsonl(paths["r0_diag"]) if r.get("task_id")} if paths["r0_diag"].exists() else {}

    # Deterministic R1 Qwen cache (exact same Qwen C0 input at temp=0)
    r1_q_cache: dict[str, dict[str, Any]] = {}
    q_traj_path = out_dir / "trajectories_qwen.jsonl"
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
            r0 = build_r0_record(f"qwen_c0_{split}", route_tag, tid, raw_map[tid], ev_map[tid], diag_map.get(tid))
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
        f"[13_weak_live] Holdout-200 Weak-Start Live E2E | tau_e={tau_e:.3f}, tau_s={tau_s:.3f} | "
        f"Failed Qwen C0={len(target_failed)} | Pending={len(pending)} | Out={out_path}"
    )

    def _run_one(tid: str) -> None:
        task = task_map[tid]
        ep = task.get("entry_point", "task_func")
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
            messages, base_rec, reverted = build_multiround_repair_messages(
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
            rec = {
                "task_id": tid,
                "split": f"qwen_c0_{split}",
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
            for fut in tqdm(as_completed(futs), total=len(futs), desc="Weak-Start Live E2E"):
                fut.result()

    S11._print_trajectory_summary(f"qwen_c0_{split}", route_tag, all_ids, existing, max_rounds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 13: Weak-Start End-to-End Pipeline vs Full-Strong Control.")
    parser.add_argument("--mode", choices=["prepare-c0", "collect", "export", "analyze", "live-routed"], required=True)
    parser.add_argument("--split", choices=["hard148", "holdout200"], default="hard148")
    parser.add_argument("--model", type=str, default="qwen")
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--eval-timeout", type=float, default=20.0)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--mc-runs", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--router-artifact", type=Path, default=None)
    parser.add_argument("--live-jsonl", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.mode == "prepare-c0":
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
