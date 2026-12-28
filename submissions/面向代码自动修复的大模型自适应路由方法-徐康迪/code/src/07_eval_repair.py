"""Stage 07 (Phase 3 / B2): Sandboxed unit-test evaluation for CI repairs & wide dataset builder.

1. Reuses `evaluate_solution` from `src/03_evaluate.py` (Windows-safe isolated subprocess)
   to evaluate `data/repair_{exp_tag}.jsonl` against BigCodeBench-Hard unit tests and
   persist results to `data/eval_{exp_tag}.jsonl` (with checkpoint/resume by `task_id`).
2. Aggregates `data/dataset_deepseek.csv`, `data/eval_deepseek.jsonl`,
   `data/repair_b2_qwen.jsonl`, `data/eval_b2_qwen.jsonl`,
   `data/repair_b2_deepseek.jsonl`, `data/eval_b2_deepseek.jsonl` (and optional Tier-3
   `b2_deepseek_thinklow`), plus exact per-task failed-test diagnostics for failed C0 tasks,
   into `data/dataset_b2_repair.csv`.

Never overwrites any Phase 1/2 files.
"""

from __future__ import annotations

import argparse
import importlib.util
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

from src.utils import (  # noqa: E402
    DATA_DIR,
    append_jsonl_record,
    load_bigcodebench_hard,
    load_jsonl,
    sanitize_model_tag,
)

# Published uncached pay-as-you-go API pricing (USD per 1M tokens), matching Stage 05:
MODEL_PRICING_USD_PER_1M: dict[str, dict[str, float]] = {
    "qwen": {"input": 0.30, "output": 1.50},
    "deepseek": {"input": 1.32, "output": 3.96},
}


def _load_module(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module {module_name} from {file_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_EVAL_MOD = _load_module("stage03_evaluate", PROJECT_ROOT / "src" / "03_evaluate.py")
_REPAIR_MOD = _load_module("stage06_repair_ci", PROJECT_ROOT / "src" / "06_repair_ci.py")
evaluate_solution = _EVAL_MOD.evaluate_solution
parse_error_signature = _REPAIR_MOD.parse_error_signature


def compute_usd_cost(model_alias: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Compute exact USD cost from prompt and completion tokens."""
    rates = MODEL_PRICING_USD_PER_1M.get(model_alias, {"input": 1.0, "output": 3.0})
    return (float(prompt_tokens) * rates["input"] + float(completion_tokens) * rates["output"]) / 1e6


def evaluate_repair_tag(
    exp_tag: str,
    task_map: dict[str, dict[str, Any]],
    ordered_task_ids: list[str],
    repair_path: Path | None = None,
    output_path: Path | None = None,
    limit: int | None = None,
    timeout: float = 20.0,
    workers: int = 6,
    force: bool = False,
) -> Path:
    """Evaluate all repaired solutions for `exp_tag` in isolated subprocess sandboxes."""
    tag = sanitize_model_tag(exp_tag)
    rep_path = repair_path or (DATA_DIR / f"repair_{tag}.jsonl")
    out_path = output_path or (DATA_DIR / f"eval_{tag}.jsonl")

    if not rep_path.exists():
        raise FileNotFoundError(f"Repair file not found: {rep_path}")

    # Deduplicate by task_id keeping latest valid record
    repair_map: dict[str, dict[str, Any]] = {}
    for rec in load_jsonl(rep_path):
        tid = rec.get("task_id")
        if tid:
            repair_map[str(tid)] = rec

    target_ids = [tid for tid in ordered_task_ids if tid in repair_map]
    if limit is not None:
        if limit <= 0:
            raise ValueError("--limit must be a positive integer.")
        target_ids = target_ids[:limit]

    if force and out_path.exists():
        out_path.unlink()

    completed_ids = {
        str(r["task_id"])
        for r in load_jsonl(out_path)
        if r.get("task_id") and "repair_pass" in r
    }
    pending_ids = [tid for tid in target_ids if tid not in completed_ids]

    print(
        f"[07_eval_repair] Exp: {tag} | Repair file: {rep_path.name} | Targeted: {len(target_ids)} "
        f"| Already evaluated: {len(target_ids) - len(pending_ids)} | Pending: {len(pending_ids)}\n"
        f"[07_eval_repair] Timeout: {timeout}s | Workers: {workers} | Output: {out_path}"
    )

    write_lock = threading.Lock()

    def _eval_one(task_id: str) -> dict[str, Any]:
        task = task_map[task_id]
        rep = repair_map[task_id]
        res = evaluate_solution(rep.get("extracted_code", ""), task["test"], timeout=timeout)
        return {
            "task_id": task_id,
            "exp_tag": tag,
            "c0_model_alias": rep.get("c0_model_alias", "deepseek"),
            "repair_model_alias": rep.get("repair_model_alias", tag),
            "r0_pass": 0,
            "r0_status": rep.get("r0_status", "fail"),
            "error_category": rep.get("error_category", "OtherRuntime"),
            "repair_pass": int(res["passed"]),
            "repair_status": res["status"],
            "repair_tests_run": int(res.get("tests_run", 0)),
            "repair_num_failures": int(res.get("num_failures", 0)),
            "repair_num_errors": int(res.get("num_errors", 0)),
            "repair_error": res.get("error", ""),
            "repair_eval_sec": float(res.get("eval_sec", 0.0)),
            "repaired": int(res["passed"] == 1),
            "timestamp": datetime.now(UTC).isoformat(),
        }

    if pending_ids:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
            futures = {executor.submit(_eval_one, tid): tid for tid in pending_ids}
            for fut in tqdm(
                as_completed(futures),
                total=len(futures),
                desc=f"Evaluating repair ({tag})",
                unit="task",
            ):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(out_path, rec)

    # Print summary for targeted tasks
    eval_map = {
        str(r["task_id"]): r
        for r in load_jsonl(out_path)
        if str(r.get("task_id")) in set(target_ids)
    }
    records = [eval_map[tid] for tid in target_ids if tid in eval_map]
    n = len(records)
    if n > 0:
        n_fixed = sum(int(r["repair_pass"]) for r in records)
        avg_sec = sum(float(r["repair_eval_sec"]) for r in records) / n
        print(
            f"[07_eval_repair] Summary for {tag} (failed tasks evaluated={n}): "
            f"Fixed={n_fixed}/{n} ({100.0 * n_fixed / n:.2f}%) | Avg sandbox time={avg_sec:.2f}s"
        )
    return out_path


def collect_r0_failure_counts(
    c0_model: str,
    failed_task_ids: list[str],
    task_map: dict[str, dict[str, Any]],
    timeout: float = 20.0,
    workers: int = 6,
) -> dict[str, dict[str, Any]]:
    """Collect exact per-task (num_failures, num_errors) for failed C0 tasks without modifying Phase 1/2 eval logs.

    Caches diagnostics to `data/r0_fail_diagnostics_{c0_model}.jsonl` so repeated dataset builds are instant.
    """
    diag_path = DATA_DIR / f"r0_fail_diagnostics_{c0_model}.jsonl"
    c0_path = DATA_DIR / f"raw_c0_{c0_model}.jsonl"
    c0_map = {str(r["task_id"]): r for r in load_jsonl(c0_path) if r.get("task_id")}

    existing = {str(r["task_id"]): r for r in load_jsonl(diag_path) if r.get("task_id")}
    pending = [tid for tid in failed_task_ids if tid not in existing and tid in c0_map]

    if pending:
        print(
            f"[07_eval_repair] Collecting exact failed-test counts for {len(pending)} failed {c0_model} C0 tasks "
            f"(cached to {diag_path.name}, zero API calls)..."
        )
        write_lock = threading.Lock()

        def _probe(task_id: str) -> dict[str, Any]:
            res = evaluate_solution(
                c0_map[task_id].get("extracted_code", ""),
                task_map[task_id]["test"],
                timeout=timeout,
            )
            num_fail = int(res.get("num_failures", 0))
            num_err = int(res.get("num_errors", 0))
            tests_run = int(res.get("tests_run", 0))
            return {
                "task_id": task_id,
                "r0_probe_status": res["status"],
                "r0_probe_tests_run": tests_run,
                "r0_num_failures": num_fail,
                "r0_num_errors": num_err,
                "r0_failed_tests_count": num_fail + num_err,
                "r0_fail_ratio": (num_fail + num_err) / max(1, tests_run) if tests_run > 0 else 1.0,
                "timestamp": datetime.now(UTC).isoformat(),
            }

        with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
            futures = {executor.submit(_probe, tid): tid for tid in pending}
            for fut in tqdm(
                as_completed(futures),
                total=len(futures),
                desc=f"R0 fail-count diagnostics ({c0_model})",
                unit="task",
            ):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(diag_path, rec)
                existing[rec["task_id"]] = rec

    return existing


def build_b2_dataset(
    c0_model: str = "deepseek",
    qwen_tag: str = "b2_qwen",
    deepseek_tag: str = "b2_deepseek",
    tier3_tag: str | None = "b2_deepseek_thinklow",
    output_csv: Path | None = None,
    timeout: float = 20.0,
    workers: int = 6,
    skip_r0_probe: bool = False,
) -> Path:
    """Merge C0 static features, CI error features, and dual-model repair logs into `data/dataset_b2_repair.csv`."""
    c0_tag = sanitize_model_tag(c0_model)
    ds_c0_path = DATA_DIR / f"dataset_{c0_tag}.csv"
    ev_c0_path = DATA_DIR / f"eval_{c0_tag}.jsonl"

    q_rep_path = DATA_DIR / f"repair_{sanitize_model_tag(qwen_tag)}.jsonl"
    q_ev_path = DATA_DIR / f"eval_{sanitize_model_tag(qwen_tag)}.jsonl"
    d_rep_path = DATA_DIR / f"repair_{sanitize_model_tag(deepseek_tag)}.jsonl"
    d_ev_path = DATA_DIR / f"eval_{sanitize_model_tag(deepseek_tag)}.jsonl"

    for p in (ds_c0_path, ev_c0_path, q_rep_path, q_ev_path, d_rep_path, d_ev_path):
        if not p.exists():
            raise FileNotFoundError(f"Required input file for B2 dataset build not found: {p}")

    base_df = pd.read_csv(ds_c0_path)
    ev_c0_map = {str(r["task_id"]): r for r in load_jsonl(ev_c0_path) if r.get("task_id")}
    q_rep_map = {str(r["task_id"]): r for r in load_jsonl(q_rep_path) if r.get("task_id")}
    q_ev_map = {str(r["task_id"]): r for r in load_jsonl(q_ev_path) if r.get("task_id")}
    d_rep_map = {str(r["task_id"]): r for r in load_jsonl(d_rep_path) if r.get("task_id")}
    d_ev_map = {str(r["task_id"]): r for r in load_jsonl(d_ev_path) if r.get("task_id")}

    # Optional Tier-3 think-low fallback
    t3_rep_map: dict[str, dict[str, Any]] = {}
    t3_ev_map: dict[str, dict[str, Any]] = {}
    if tier3_tag:
        t3_rep_path = DATA_DIR / f"repair_{sanitize_model_tag(tier3_tag)}.jsonl"
        t3_ev_path = DATA_DIR / f"eval_{sanitize_model_tag(tier3_tag)}.jsonl"
        if t3_rep_path.exists() and t3_ev_path.exists():
            t3_rep_map = {str(r["task_id"]): r for r in load_jsonl(t3_rep_path) if r.get("task_id")}
            t3_ev_map = {str(r["task_id"]): r for r in load_jsonl(t3_ev_path) if r.get("task_id")}

    tasks = load_bigcodebench_hard()
    task_map = {t["task_id"]: t for t in tasks}

    failed_ids = [
        str(row["task_id"])
        for _, row in base_df.iterrows()
        if int(row["r0_pass"]) == 0
    ]
    r0_diag_map: dict[str, dict[str, Any]] = {}
    if not skip_r0_probe:
        r0_diag_map = collect_r0_failure_counts(
            c0_model=c0_tag,
            failed_task_ids=failed_ids,
            task_map=task_map,
            timeout=timeout,
            workers=workers,
        )

    rows: list[dict[str, Any]] = []
    missing_qwen = 0
    missing_deepseek = 0

    for _, base_row in base_df.iterrows():
        tid = str(base_row["task_id"])
        r0_pass = int(base_row["r0_pass"])
        ev0 = ev_c0_map.get(tid, {})
        r0_status = str(ev0.get("r0_status", base_row.get("r0_status", "")))
        r0_error = str(ev0.get("r0_error", ""))
        r0_tests_run = int(ev0.get("r0_tests_run", 0))
        r0_eval_sec = float(ev0.get("r0_eval_sec", 0.0))

        t0_in = int(base_row["t0_prompt_tokens"])
        t0_out = int(base_row["t0_completion_tokens"])
        t0_tot = int(base_row["t0_total_tokens"])
        t0_cost_usd = compute_usd_cost(c0_tag, t0_in, t0_out)

        if r0_pass == 1:
            error_feats = {
                "error_category": "Passed",
                "exception_type": "None",
                "failed_test_name": "",
                "raw_error_len": 0,
                "cleaned_trace_len": 0,
                "traceback_lines": 0,
                "traceback_depth": 0,
                "has_task_func_frame": 0,
                "error_is_assertion": 0,
                "error_is_runtime": 0,
                "error_is_timeout_or_import": 0,
                "r0_num_failures": 0,
                "r0_num_errors": 0,
                "r0_failed_tests_count": 0,
                "r0_fail_ratio": 0.0,
            }
        else:
            sig = parse_error_signature(r0_status=r0_status, r0_error=r0_error)
            diag = r0_diag_map.get(tid, {})
            num_f = int(diag.get("r0_num_failures", 1 if sig["error_is_assertion"] else 0))
            num_e = int(diag.get("r0_num_errors", 0 if sig["error_is_assertion"] else 1))
            failed_cnt = int(diag.get("r0_failed_tests_count", max(1, num_f + num_e)))
            fail_ratio = float(
                diag.get(
                    "r0_fail_ratio",
                    failed_cnt / max(1, r0_tests_run) if r0_tests_run > 0 else 1.0,
                )
            )
            error_feats = {
                "error_category": sig["error_category"],
                "exception_type": sig["exception_type"],
                "failed_test_name": sig["failed_test_name"],
                "raw_error_len": sig["raw_error_len"],
                "cleaned_trace_len": sig["cleaned_trace_len"],
                "traceback_lines": sig["traceback_lines"],
                "traceback_depth": sig["traceback_depth"],
                "has_task_func_frame": sig["has_task_func_frame"],
                "error_is_assertion": sig["error_is_assertion"],
                "error_is_runtime": sig["error_is_runtime"],
                "error_is_timeout_or_import": sig["error_is_timeout_or_import"],
                "r0_num_failures": num_f,
                "r0_num_errors": num_e,
                "r0_failed_tests_count": failed_cnt,
                "r0_fail_ratio": round(fail_ratio, 4),
            }

        # Qwen repair metrics (zero cost & already passing if r0_pass == 1)
        if r0_pass == 1:
            q_present = 1
            q_pass = 1
            q_repaired = 0
            q_status = "skipped_c0_pass"
            q_in = q_out = q_tot = 0
            q_lat = q_eval_sec = 0.0
            q_changed = 0
            q_finish = "skipped"
            q_cost_usd = 0.0
        elif tid in q_rep_map and tid in q_ev_map:
            qr = q_rep_map[tid]
            qe = q_ev_map[tid]
            q_present = 1
            q_pass = int(qe["repair_pass"])
            q_repaired = int(q_pass == 1)
            q_status = str(qe.get("repair_status", ""))
            q_in = int(qr.get("prompt_tokens", 0))
            q_out = int(qr.get("completion_tokens", 0))
            q_tot = int(qr.get("total_tokens", q_in + q_out))
            q_lat = float(qr.get("latency_sec", 0.0))
            q_eval_sec = float(qe.get("repair_eval_sec", 0.0))
            q_changed = int(bool(qr.get("code_changed", True)))
            q_finish = str(qr.get("finish_reason", ""))
            q_cost_usd = compute_usd_cost("qwen", q_in, q_out)
        else:
            missing_qwen += 1
            q_present = 0
            q_pass = 0
            q_repaired = 0
            q_status = "missing"
            q_in = q_out = q_tot = 0
            q_lat = q_eval_sec = 0.0
            q_changed = 0
            q_finish = "missing"
            q_cost_usd = 0.0

        # DeepSeek repair metrics
        if r0_pass == 1:
            d_present = 1
            d_pass = 1
            d_repaired = 0
            d_status = "skipped_c0_pass"
            d_in = d_out = d_tot = 0
            d_lat = d_eval_sec = 0.0
            d_changed = 0
            d_finish = "skipped"
            d_cost_usd = 0.0
        elif tid in d_rep_map and tid in d_ev_map:
            dr = d_rep_map[tid]
            de = d_ev_map[tid]
            d_present = 1
            d_pass = int(de["repair_pass"])
            d_repaired = int(d_pass == 1)
            d_status = str(de.get("repair_status", ""))
            d_in = int(dr.get("prompt_tokens", 0))
            d_out = int(dr.get("completion_tokens", 0))
            d_tot = int(dr.get("total_tokens", d_in + d_out))
            d_lat = float(dr.get("latency_sec", 0.0))
            d_eval_sec = float(de.get("repair_eval_sec", 0.0))
            d_changed = int(bool(dr.get("code_changed", True)))
            d_finish = str(dr.get("finish_reason", ""))
            d_cost_usd = compute_usd_cost("deepseek", d_in, d_out)
        else:
            missing_deepseek += 1
            d_present = 0
            d_pass = 0
            d_repaired = 0
            d_status = "missing"
            d_in = d_out = d_tot = 0
            d_lat = d_eval_sec = 0.0
            d_changed = 0
            d_finish = "missing"
            d_cost_usd = 0.0

        row: dict[str, Any] = {
            "task_id": tid,
            "c0_model_alias": c0_tag,
            "r0_pass": r0_pass,
            "needs_repair": int(r0_pass == 0),
            "r0_status": r0_status,
            "r0_tests_run": r0_tests_run,
            "r0_eval_sec": r0_eval_sec,
            # C0 generation cost & latency
            "t0_prompt_tokens": t0_in,
            "t0_completion_tokens": t0_out,
            "t0_total_tokens": t0_tot,
            "t0_latency_sec": float(base_row["t0_latency_sec"]),
            "t0_cost_usd": t0_cost_usd,
            # Phase 1 static self-review reference on same C0
            "static_deepseek_r1_pass": int(base_row["r1_pass"]),
            # 5 zero-token static code risk features + auxiliary code metrics
            "syntax_valid": int(base_row["syntax_valid"]),
            "cyclomatic_complexity": int(base_row["cyclomatic_complexity"]),
            "cc_max": int(base_row["cc_max"]),
            "loc": int(base_row["loc"]),
            "total_lines": int(base_row["total_lines"]),
            "ast_max_depth": int(base_row["ast_max_depth"]),
            "external_api_calls": int(base_row["external_api_calls"]),
            "num_imports": int(base_row["num_imports"]),
            "ruff_warnings": int(base_row["ruff_warnings"]),
            # Zero-cost CI error features
            **error_feats,
            # Qwen CI repair results & costs
            "qwen_evaluated": q_present,
            "qwen_repair_pass": q_pass,
            "qwen_repaired": q_repaired,
            "qwen_repair_status": q_status,
            "qwen_prompt_tokens": q_in,
            "qwen_completion_tokens": q_out,
            "qwen_total_tokens": q_tot,
            "qwen_cost_usd": q_cost_usd,
            "qwen_latency_sec": q_lat,
            "qwen_eval_sec": q_eval_sec,
            "qwen_code_changed": q_changed,
            "qwen_finish_reason": q_finish,
            # DeepSeek CI repair results & costs
            "deepseek_evaluated": d_present,
            "deepseek_repair_pass": d_pass,
            "deepseek_repaired": d_repaired,
            "deepseek_repair_status": d_status,
            "deepseek_prompt_tokens": d_in,
            "deepseek_completion_tokens": d_out,
            "deepseek_total_tokens": d_tot,
            "deepseek_cost_usd": d_cost_usd,
            "deepseek_latency_sec": d_lat,
            "deepseek_eval_sec": d_eval_sec,
            "deepseek_code_changed": d_changed,
            "deepseek_finish_reason": d_finish,
            # Complementarity / oracle union indicators
            "union_repair_pass": int(r0_pass == 1 or q_pass == 1 or d_pass == 1),
            "both_repaired": int(r0_pass == 0 and q_pass == 1 and d_pass == 1),
            "qwen_only_repaired": int(r0_pass == 0 and q_pass == 1 and d_pass == 0),
            "deepseek_only_repaired": int(r0_pass == 0 and q_pass == 0 and d_pass == 1),
            "neither_repaired": int(r0_pass == 0 and q_pass == 0 and d_pass == 0),
        }

        # Optional Tier-3 think-low columns if present
        if t3_rep_map and t3_ev_map:
            if tid in t3_rep_map and tid in t3_ev_map:
                t3r = t3_rep_map[tid]
                t3e = t3_ev_map[tid]
                t3_in = int(t3r.get("prompt_tokens", 0))
                t3_out = int(t3r.get("completion_tokens", 0))
                row["tier3_evaluated"] = 1
                row["tier3_repair_pass"] = int(t3e["repair_pass"])
                row["tier3_total_tokens"] = int(t3r.get("total_tokens", t3_in + t3_out))
                row["tier3_reasoning_tokens"] = int(t3r.get("reasoning_tokens", 0))
                row["tier3_cost_usd"] = compute_usd_cost("deepseek", t3_in, t3_out)
                row["tier3_latency_sec"] = float(t3r.get("latency_sec", 0.0))
                row["tier3_eval_sec"] = float(t3e.get("repair_eval_sec", 0.0))
            else:
                row["tier3_evaluated"] = 0
                row["tier3_repair_pass"] = int(row["union_repair_pass"])
                row["tier3_total_tokens"] = 0
                row["tier3_reasoning_tokens"] = 0
                row["tier3_cost_usd"] = 0.0
                row["tier3_latency_sec"] = 0.0
                row["tier3_eval_sec"] = 0.0

        rows.append(row)

    out_csv = output_csv or (DATA_DIR / "dataset_b2_repair.csv")
    df = pd.DataFrame(rows)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False, encoding="utf-8-sig")

    fails = df[df["needs_repair"] == 1]
    n_all = len(df)
    n_fail = len(fails)
    print(f"\n[07_eval_repair] Saved wide B2 repair dataset ({n_all} tasks, {n_fail} failed C0) to: {out_csv}")
    if missing_qwen or missing_deepseek:
        print(
            f"[07_eval_repair] Note: partial coverage (missing_qwen={missing_qwen}, missing_deepseek={missing_deepseek})."
        )
    if n_fail > 0 and missing_qwen == 0 and missing_deepseek == 0:
        q_fix = int(fails["qwen_repaired"].sum())
        d_fix = int(fails["deepseek_repaired"].sum())
        both_fix = int(fails["both_repaired"].sum())
        q_only = int(fails["qwen_only_repaired"].sum())
        d_only = int(fails["deepseek_only_repaired"].sum())
        c0_pass = int(df["r0_pass"].sum())
        print(
            f"  DeepSeek C0 Pass@1          : {c0_pass}/{n_all} ({100.0 * c0_pass / n_all:.2f}%)\n"
            f"  Always-Qwen-Repair Pass@1   : {c0_pass + q_fix}/{n_all} ({100.0 * (c0_pass + q_fix) / n_all:.2f}%) "
            f"[Fixed {q_fix}/{n_fail} = {100.0 * q_fix / n_fail:.1f}%]\n"
            f"  Always-DeepSeek-Repair Pass : {c0_pass + d_fix}/{n_all} ({100.0 * (c0_pass + d_fix) / n_all:.2f}%) "
            f"[Fixed {d_fix}/{n_fail} = {100.0 * d_fix / n_fail:.1f}%]\n"
            f"  Cascade Union (Qwen->DS)    : {int(df['union_repair_pass'].sum())}/{n_all} "
            f"({100.0 * df['union_repair_pass'].mean():.2f}%) "
            f"[Both={both_fix}, Qwen-only={q_only}, DeepSeek-only={d_only}]"
        )
    return out_csv


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 07 (B2): Evaluate CI repair JSONLs in local sandbox and build dataset_b2_repair.csv."
    )
    parser.add_argument(
        "--exp-tag",
        type=str,
        nargs="*",
        default=None,
        help="One or more repair experiment tags to evaluate (e.g., --exp-tag b2_qwen b2_deepseek).",
    )
    parser.add_argument(
        "--c0-model",
        type=str,
        default="deepseek",
        help="Source C0 model alias (default: deepseek).",
    )
    parser.add_argument(
        "--qwen-tag",
        type=str,
        default="b2_qwen",
        help="Repair tag for lightweight Qwen repair when building dataset (default: b2_qwen).",
    )
    parser.add_argument(
        "--deepseek-tag",
        type=str,
        default="b2_deepseek",
        help="Repair tag for strong DeepSeek repair when building dataset (default: b2_deepseek).",
    )
    parser.add_argument(
        "--tier3-tag",
        type=str,
        default="b2_deepseek_thinklow",
        help="Optional Tier-3 repair tag to include if present (default: b2_deepseek_thinklow).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only evaluate the first N repaired tasks per tag (for smoke testing).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Timeout in seconds per unit-test execution (default: 20.0).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=6,
        help="Number of concurrent sandbox worker processes (default: 6).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-evaluate targeted tags from scratch, overwriting existing eval_{exp_tag}.jsonl.",
    )
    parser.add_argument(
        "--build-dataset",
        action="store_true",
        help="Build merged wide table `data/dataset_b2_repair.csv`.",
    )
    parser.add_argument(
        "--dataset-output",
        type=Path,
        default=None,
        help="Optional custom output path for merged B2 CSV (default: data/dataset_b2_repair.csv).",
    )
    parser.add_argument(
        "--skip-r0-probe",
        action="store_true",
        help="Skip local R0 failed-test count probe when building dataset (useful for fast smoke checks).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    tasks = load_bigcodebench_hard()
    task_map = {t["task_id"]: t for t in tasks}
    ordered_ids = [t["task_id"] for t in tasks]

    if args.exp_tag:
        for tag in args.exp_tag:
            evaluate_repair_tag(
                exp_tag=tag,
                task_map=task_map,
                ordered_task_ids=ordered_ids,
                limit=args.limit,
                timeout=args.timeout,
                workers=args.workers,
                force=args.force,
            )

    if args.build_dataset:
        build_b2_dataset(
            c0_model=args.c0_model,
            qwen_tag=args.qwen_tag,
            deepseek_tag=args.deepseek_tag,
            tier3_tag=args.tier3_tag,
            output_csv=args.dataset_output,
            timeout=args.timeout,
            workers=args.workers,
            skip_r0_probe=args.skip_r0_probe,
        )

    if not args.exp_tag and not args.build_dataset:
        print("[07_eval_repair] Nothing requested. Pass --exp-tag <tag> and/or --build-dataset.")


if __name__ == "__main__":
    main()
