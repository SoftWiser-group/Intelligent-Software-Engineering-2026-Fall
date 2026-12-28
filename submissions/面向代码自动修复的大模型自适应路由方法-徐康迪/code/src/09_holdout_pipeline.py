"""Stage 09 (Phase 4 / Holdout-200): Disjoint BigCodeBench-Full (Non-Hard) 200-task OOD Pipeline.

Strictly isolates all data in `data/holdout200/` so zero Phase 1/2/3 files are ever modified.
Reuses exact prompts, sandbox evaluator, static risk extractor, and CI traceback parser from
Stages 01, 03, 04, 06, and 07 for 100% methodological parity with BigCodeBench-Hard.

Sub-commands (can be combined or invoked individually):
  --prepare-holdout   Sample 200 disjoint tasks from BigCodeBench-Full \\ BigCodeBench-Hard
  --canonical-check   Verify canonical solutions locally on the 200 holdout tasks
  --gen-c0            Generate DeepSeek C0 solutions (concurrent, checkpoint/resume)
  --eval-c0           Evaluate C0 solutions in local Windows-safe sandbox
  --repair-model M    Run CI execution-guided repair on failed C0 tasks (e.g., qwen, deepseek)
  --eval-repair TAGS  Evaluate repair JSONLs in local sandbox
  --build-dataset     Extract 5 static features + CI error features -> dataset_b2_holdout200.csv
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import random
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
    call_chat_completion,
    create_openai_client,
    extract_python_code,
    load_bigcodebench_hard,
    load_completed_task_ids,
    load_jsonl,
    load_model_config,
    sanitize_model_tag,
    write_jsonl,
)

HOLDOUT_DIR = DATA_DIR / "holdout200"
HOLDOUT_TASKS_PATH = HOLDOUT_DIR / "bigcodebench_holdout200.jsonl"
CANONICAL_EVAL_PATH = HOLDOUT_DIR / "canonical_eval.jsonl"
RAW_C0_PATH = HOLDOUT_DIR / "raw_c0_deepseek.jsonl"
EVAL_C0_PATH = HOLDOUT_DIR / "eval_c0_deepseek.jsonl"
DATASET_CSV_PATH = HOLDOUT_DIR / "dataset_b2_holdout200.csv"

MODEL_PRICING_USD_PER_1M: dict[str, dict[str, float]] = {
    "qwen": {"input": 0.30, "output": 1.50},
    "deepseek": {"input": 1.32, "output": 3.96},
}


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_GEN_MOD = _load_mod("stage01_generate", PROJECT_ROOT / "src" / "01_generate.py")
_EVAL_MOD = _load_mod("stage03_evaluate", PROJECT_ROOT / "src" / "03_evaluate.py")
_RISK_MOD = _load_mod("stage04_extract_risk", PROJECT_ROOT / "src" / "04_extract_risk.py")
_REP_MOD = _load_mod("stage06_repair_ci", PROJECT_ROOT / "src" / "06_repair_ci.py")

build_generation_messages = _GEN_MOD.build_generation_messages
evaluate_solution = _EVAL_MOD.evaluate_solution
extract_risk_features = _RISK_MOD.extract_risk_features
resolve_ruff_binary = _RISK_MOD._resolve_ruff_binary
parse_error_signature = _REP_MOD.parse_error_signature
build_repair_messages = _REP_MOD.build_repair_messages


def compute_usd_cost(model_alias: str, prompt_tokens: int, completion_tokens: int) -> float:
    rates = MODEL_PRICING_USD_PER_1M.get(model_alias, {"input": 1.0, "output": 3.0})
    return (float(prompt_tokens) * rates["input"] + float(completion_tokens) * rates["output"]) / 1e6


def prepare_holdout_set(n_sample: int = 200, seed: int = 2026, force: bool = False) -> list[dict[str, Any]]:
    """Sample `n_sample` disjoint non-Hard tasks from BigCodeBench-Full."""
    if HOLDOUT_TASKS_PATH.exists() and not force:
        tasks = load_jsonl(HOLDOUT_TASKS_PATH)
        hard_ids = {t["task_id"] for t in load_bigcodebench_hard()}
        holdout_ids = {t["task_id"] for t in tasks}
        assert len(holdout_ids & hard_ids) == 0, "Overlap detected with BigCodeBench-Hard!"
        print(
            f"[09_holdout] Loaded existing disjoint holdout snapshot: {len(tasks)} tasks "
            f"(0 overlap with 148 Hard tasks) -> {HOLDOUT_TASKS_PATH}"
        )
        return tasks

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    from bigcodebench.data import get_bigcodebench

    hard_tasks = load_bigcodebench_hard()
    hard_ids = {t["task_id"] for t in hard_tasks}

    full_map = get_bigcodebench(subset="full")
    # Deterministic numeric sort by task number (BigCodeBench/<idx>)
    def _task_num(tid: str) -> int:
        try:
            return int(tid.split("/")[-1])
        except Exception:
            return 0

    non_hard = [
        full_map[tid]
        for tid in sorted(full_map.keys(), key=_task_num)
        if tid not in hard_ids
    ]
    print(
        f"[09_holdout] BigCodeBench-Full={len(full_map)} | Hard={len(hard_ids)} "
        f"| Disjoint Non-Hard pool={len(non_hard)}"
    )

    rng = random.Random(seed)
    sampled = rng.sample(non_hard, k=n_sample)
    sampled.sort(key=lambda t: _task_num(t["task_id"]))

    sampled_ids = {t["task_id"] for t in sampled}
    assert len(sampled_ids & hard_ids) == 0, "Leakage check failed: overlap with BigCodeBench-Hard!"
    assert len(sampled) == n_sample

    HOLDOUT_DIR.mkdir(parents=True, exist_ok=True)
    write_jsonl(HOLDOUT_TASKS_PATH, sampled)
    print(
        f"[09_holdout] Saved {len(sampled)} strictly disjoint non-Hard tasks (seed={seed}) "
        f"to: {HOLDOUT_TASKS_PATH}"
    )
    return sampled


def load_holdout_tasks() -> list[dict[str, Any]]:
    if not HOLDOUT_TASKS_PATH.exists():
        raise FileNotFoundError(f"Holdout snapshot not found: {HOLDOUT_TASKS_PATH}. Run --prepare-holdout first.")
    return load_jsonl(HOLDOUT_TASKS_PATH)


def run_canonical_check(tasks: list[dict[str, Any]], timeout: float, workers: int) -> None:
    completed = {str(r["task_id"]) for r in load_jsonl(CANONICAL_EVAL_PATH) if r.get("task_id")}
    pending = [t for t in tasks if t["task_id"] not in completed]
    print(
        f"[09_holdout] Canonical sanity check: Total={len(tasks)} | Done={len(tasks) - len(pending)} | Pending={len(pending)}"
    )
    write_lock = threading.Lock()

    def _check_one(task: dict[str, Any]) -> dict[str, Any]:
        full_ref = task["code_prompt"] + "\n" + task["canonical_solution"]
        res = evaluate_solution(full_ref, task["test"], timeout=timeout)
        return {
            "task_id": task["task_id"],
            "canonical_pass": int(res["passed"]),
            "status": res["status"],
            "tests_run": int(res.get("tests_run", 0)),
            "error": res.get("error", ""),
            "eval_sec": float(res.get("eval_sec", 0.0)),
            "timestamp": datetime.now(UTC).isoformat(),
        }

    if pending:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
            futures = {executor.submit(_check_one, t): t["task_id"] for t in pending}
            for fut in tqdm(as_completed(futures), total=len(futures), desc="Holdout Canonical Check"):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(CANONICAL_EVAL_PATH, rec)

    all_recs = {str(r["task_id"]): r for r in load_jsonl(CANONICAL_EVAL_PATH) if r.get("task_id")}
    n_pass = sum(int(all_recs[t["task_id"]]["canonical_pass"]) for t in tasks if t["task_id"] in all_recs)
    print(f"[09_holdout] Holdout Canonical Pass Rate: {n_pass}/{len(tasks)} ({100.0 * n_pass / len(tasks):.1f}%)")


def run_generate_c0(
    tasks: list[dict[str, Any]],
    c0_model: str = "deepseek",
    thinking: str | None = "disabled",
    temperature: float = 0.0,
    max_tokens: int = 4096,
    timeout: float = 120.0,
    workers: int = 6,
    limit: int | None = None,
) -> None:
    target = tasks[:limit] if limit is not None else tasks
    thinking_arg = None if thinking in {None, "auto"} else thinking
    config = load_model_config(model_alias=c0_model, thinking=thinking_arg)
    completed = load_completed_task_ids(RAW_C0_PATH)
    pending = [t for t in target if t["task_id"] not in completed]

    print(
        f"[09_holdout] C0 Gen: {config.alias} ({config.model_name}) | thinking={config.thinking} "
        f"| Target={len(target)} | Done={len(target) - len(pending)} | Pending={len(pending)} | workers={workers}"
    )
    if not pending:
        print("[09_holdout] All target C0 tasks already generated.")
        return

    write_lock = threading.Lock()
    done_cnt = fail_cnt = non_stop = empty_cnt = tok_sum = 0
    lat_sum = 0.0

    def _gen_one(task: dict[str, Any]) -> dict[str, Any]:
        tid = task["task_id"]
        ep = task.get("entry_point", "task_func")
        messages = build_generation_messages(task["instruct_prompt"])
        client = create_openai_client(config, timeout=timeout)
        res = call_chat_completion(
            client=client,
            model_name=config.model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            thinking=config.thinking,
        )
        code = extract_python_code(res.raw_response, entry_point=ep)
        return {
            "task_id": tid,
            "model_alias": config.alias,
            "model_name": config.model_name,
            "entry_point": ep,
            "temperature": temperature,
            "raw_response": res.raw_response,
            "reasoning_content": res.reasoning_content,
            "extracted_code": code,
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "total_tokens": res.total_tokens,
            "latency_sec": res.latency_sec,
            "finish_reason": res.finish_reason,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        futures = {executor.submit(_gen_one, t): t["task_id"] for t in pending}
        for fut in tqdm(as_completed(futures), total=len(futures), desc="Holdout C0 Gen", unit="task"):
            tid = futures[fut]
            try:
                rec = fut.result()
                if not rec["extracted_code"]:
                    empty_cnt += 1
                    tqdm.write(f"[Warning] Empty code for {tid}")
                if rec["finish_reason"] != "stop":
                    non_stop += 1
                    tqdm.write(f"[Warning] {tid} finish_reason={rec['finish_reason']} (out={rec['completion_tokens']})")
                with write_lock:
                    append_jsonl_record(RAW_C0_PATH, rec)
                done_cnt += 1
                tok_sum += rec["total_tokens"]
                lat_sum += rec["latency_sec"]
            except Exception as exc:
                fail_cnt += 1
                tqdm.write(f"[Error] C0 gen failed for {tid}: {exc}")

    avg_t = tok_sum / done_cnt if done_cnt else 0.0
    avg_l = lat_sum / done_cnt if done_cnt else 0.0
    print(
        f"[09_holdout] C0 Done! Newly generated={done_cnt} | Failed={fail_cnt} | Non-stop={non_stop} | Empty={empty_cnt} "
        f"| Avg tokens={avg_t:.1f} | Avg latency={avg_l:.2f}s"
    )


def run_eval_c0(tasks: list[dict[str, Any]], timeout: float = 20.0, workers: int = 6, limit: int | None = None) -> None:
    c0_map = {str(r["task_id"]): r for r in load_jsonl(RAW_C0_PATH) if r.get("task_id")}
    task_map = {t["task_id"]: t for t in tasks}
    target_ids = [t["task_id"] for t in tasks if t["task_id"] in c0_map]
    if limit is not None:
        target_ids = target_ids[:limit]

    completed = {str(r["task_id"]) for r in load_jsonl(EVAL_C0_PATH) if r.get("task_id") and "r0_pass" in r}
    pending = [tid for tid in target_ids if tid not in completed]
    print(
        f"[09_holdout] Eval C0: Targeted={len(target_ids)} | Done={len(target_ids) - len(pending)} | Pending={len(pending)}"
    )
    write_lock = threading.Lock()

    def _eval_one(tid: str) -> dict[str, Any]:
        res = evaluate_solution(c0_map[tid].get("extracted_code", ""), task_map[tid]["test"], timeout=timeout)
        nf = int(res.get("num_failures", 0))
        ne = int(res.get("num_errors", 0))
        tr = int(res.get("tests_run", 0))
        return {
            "task_id": tid,
            "model_alias": "deepseek",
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

    if pending:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
            futures = {executor.submit(_eval_one, tid): tid for tid in pending}
            for fut in tqdm(as_completed(futures), total=len(futures), desc="Holdout C0 Eval", unit="task"):
                rec = fut.result()
                with write_lock:
                    append_jsonl_record(EVAL_C0_PATH, rec)

    eval_map = {str(r["task_id"]): r for r in load_jsonl(EVAL_C0_PATH) if str(r.get("task_id")) in set(target_ids)}
    recs = [eval_map[tid] for tid in target_ids if tid in eval_map]
    n_pass = sum(int(r["r0_pass"]) for r in recs)
    n_fail = len(recs) - n_pass
    print(
        f"[09_holdout] C0 Eval Summary (n={len(recs)}): Pass@1={n_pass}/{len(recs)} "
        f"({100.0 * n_pass / max(1, len(recs)):.2f}%) | Failed={n_fail}"
    )


def run_repair(
    tasks: list[dict[str, Any]],
    repair_model: str,
    exp_tag: str | None = None,
    thinking: str | None = None,
    temperature: float = 0.0,
    max_tokens: int = 4096,
    timeout: float = 120.0,
    workers: int = 6,
    limit: int | None = None,
) -> None:
    thinking_arg = None if thinking in {None, "auto"} else thinking
    config = load_model_config(model_alias=repair_model, thinking=thinking_arg)
    tag = sanitize_model_tag(exp_tag or f"b2_{config.alias}")
    out_path = HOLDOUT_DIR / f"repair_{tag}.jsonl"

    c0_map = {str(r["task_id"]): r for r in load_jsonl(RAW_C0_PATH) if r.get("task_id")}
    ev_map = {str(r["task_id"]): r for r in load_jsonl(EVAL_C0_PATH) if r.get("task_id")}
    task_map = {t["task_id"]: t for t in tasks}

    failed_ids = [
        t["task_id"]
        for t in tasks
        if t["task_id"] in c0_map and t["task_id"] in ev_map and int(ev_map[t["task_id"]]["r0_pass"]) == 0
    ]
    if limit is not None:
        failed_ids = failed_ids[:limit]

    completed = load_completed_task_ids(out_path)
    pending = [tid for tid in failed_ids if tid not in completed]
    print(
        f"[09_holdout] CI Repair ({tag}): model={config.model_name} thinking={config.thinking} "
        f"| Failed targeted={len(failed_ids)} | Done={len(failed_ids) - len(pending)} | Pending={len(pending)}"
    )
    if not pending:
        print(f"[09_holdout] All targeted repairs for {tag} already completed.")
        return

    write_lock = threading.Lock()
    done_cnt = fail_cnt = non_stop = empty_cnt = tok_sum = 0
    lat_sum = 0.0

    def _repair_one(tid: str) -> dict[str, Any]:
        task = task_map[tid]
        c0_rec = c0_map[tid]
        ev_rec = ev_map[tid]
        ep = task.get("entry_point", "task_func")
        c0_code = c0_rec["extracted_code"]
        r0_status = str(ev_rec.get("r0_status", "fail"))
        r0_error = str(ev_rec.get("r0_error", ""))
        sig = parse_error_signature(r0_status=r0_status, r0_error=r0_error, max_trace_chars=1000)
        messages = build_repair_messages(task["instruct_prompt"], c0_code, r0_status, sig)

        client = create_openai_client(config, timeout=timeout)
        res = call_chat_completion(
            client=client,
            model_name=config.model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            thinking=config.thinking,
        )
        code = extract_python_code(res.raw_response, entry_point=ep)
        return {
            "task_id": tid,
            "exp_tag": tag,
            "c0_model_alias": "deepseek",
            "repair_model_alias": config.alias,
            "repair_model_name": config.model_name,
            "repair_thinking": config.thinking or "auto",
            "entry_point": ep,
            "temperature": temperature,
            "r0_status": r0_status,
            "error_category": sig["error_category"],
            "exception_type": sig["exception_type"],
            "failed_test_name": sig["failed_test_name"],
            "cleaned_traceback": sig["cleaned_traceback"],
            "raw_response": res.raw_response,
            "reasoning_content": res.reasoning_content,
            "extracted_code": code,
            "code_changed": code.strip() != c0_code.strip(),
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "reasoning_tokens": res.reasoning_tokens,
            "total_tokens": res.total_tokens,
            "latency_sec": res.latency_sec,
            "finish_reason": res.finish_reason,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        futures = {executor.submit(_repair_one, tid): tid for tid in pending}
        for fut in tqdm(as_completed(futures), total=len(futures), desc=f"Holdout Repair ({tag})", unit="task"):
            tid = futures[fut]
            try:
                rec = fut.result()
                if not rec["extracted_code"]:
                    empty_cnt += 1
                if rec["finish_reason"] != "stop":
                    non_stop += 1
                    tqdm.write(f"[Warning] {tid} finish_reason={rec['finish_reason']} (out={rec['completion_tokens']})")
                with write_lock:
                    append_jsonl_record(out_path, rec)
                done_cnt += 1
                tok_sum += rec["total_tokens"]
                lat_sum += rec["latency_sec"]
            except Exception as exc:
                fail_cnt += 1
                tqdm.write(f"[Error] Repair failed for {tid}: {exc}")

    avg_t = tok_sum / done_cnt if done_cnt else 0.0
    avg_l = lat_sum / done_cnt if done_cnt else 0.0
    print(
        f"[09_holdout] Repair ({tag}) Done! Newly repaired={done_cnt} | Failed={fail_cnt} | Non-stop={non_stop} "
        f"| Empty={empty_cnt} | Avg tokens={avg_t:.1f} | Avg latency={avg_l:.2f}s"
    )


def run_eval_repair(tasks: list[dict[str, Any]], exp_tags: list[str], timeout: float = 20.0, workers: int = 6, limit: int | None = None) -> None:
    task_map = {t["task_id"]: t for t in tasks}
    ordered_ids = [t["task_id"] for t in tasks]
    for raw_tag in exp_tags:
        tag = sanitize_model_tag(raw_tag)
        rep_path = HOLDOUT_DIR / f"repair_{tag}.jsonl"
        out_path = HOLDOUT_DIR / f"eval_{tag}.jsonl"
        rep_map = {str(r["task_id"]): r for r in load_jsonl(rep_path) if r.get("task_id")}
        target_ids = [tid for tid in ordered_ids if tid in rep_map]
        if limit is not None:
            target_ids = target_ids[:limit]

        completed = {str(r["task_id"]) for r in load_jsonl(out_path) if r.get("task_id") and "repair_pass" in r}
        pending = [tid for tid in target_ids if tid not in completed]
        print(
            f"[09_holdout] Eval Repair ({tag}): Targeted={len(target_ids)} | Done={len(target_ids) - len(pending)} | Pending={len(pending)}"
        )
        write_lock = threading.Lock()

        def _eval_one(tid: str) -> dict[str, Any]:
            rep = rep_map[tid]
            res = evaluate_solution(rep.get("extracted_code", ""), task_map[tid]["test"], timeout=timeout)
            return {
                "task_id": tid,
                "exp_tag": tag,
                "c0_model_alias": "deepseek",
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

        if pending:
            with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
                futures = {executor.submit(_eval_one, tid): tid for tid in pending}
                for fut in tqdm(as_completed(futures), total=len(futures), desc=f"Holdout Eval ({tag})", unit="task"):
                    rec = fut.result()
                    with write_lock:
                        append_jsonl_record(out_path, rec)

        ev_map = {str(r["task_id"]): r for r in load_jsonl(out_path) if str(r.get("task_id")) in set(target_ids)}
        recs = [ev_map[tid] for tid in target_ids if tid in ev_map]
        n_fix = sum(int(r["repair_pass"]) for r in recs)
        print(
            f"[09_holdout] Eval Repair ({tag}) Summary: Fixed={n_fix}/{len(recs)} "
            f"({100.0 * n_fix / max(1, len(recs)):.2f}%)"
        )


def build_holdout_dataset(tasks: list[dict[str, Any]]) -> Path:
    c0_map = {str(r["task_id"]): r for r in load_jsonl(RAW_C0_PATH) if r.get("task_id")}
    ev0_map = {str(r["task_id"]): r for r in load_jsonl(EVAL_C0_PATH) if r.get("task_id")}
    q_rep_map = {str(r["task_id"]): r for r in load_jsonl(HOLDOUT_DIR / "repair_b2_qwen.jsonl") if r.get("task_id")}
    q_ev_map = {str(r["task_id"]): r for r in load_jsonl(HOLDOUT_DIR / "eval_b2_qwen.jsonl") if r.get("task_id")}
    d_rep_map = {str(r["task_id"]): r for r in load_jsonl(HOLDOUT_DIR / "repair_b2_deepseek.jsonl") if r.get("task_id")}
    d_ev_map = {str(r["task_id"]): r for r in load_jsonl(HOLDOUT_DIR / "eval_b2_deepseek.jsonl") if r.get("task_id")}

    ruff_cmd = resolve_ruff_binary()
    rows: list[dict[str, Any]] = []

    for task in tqdm(tasks, desc="Building Holdout-200 Wide Dataset", unit="task"):
        tid = task["task_id"]
        if tid not in c0_map or tid not in ev0_map:
            continue
        c0 = c0_map[tid]
        ev0 = ev0_map[tid]
        r0_pass = int(ev0["r0_pass"])
        r0_status = str(ev0.get("r0_status", ""))
        r0_error = str(ev0.get("r0_error", ""))
        r0_tests_run = int(ev0.get("r0_tests_run", 0))
        r0_eval_sec = float(ev0.get("r0_eval_sec", 0.0))

        t0_in = int(c0.get("prompt_tokens", 0))
        t0_out = int(c0.get("completion_tokens", 0))
        t0_tot = int(c0.get("total_tokens", t0_in + t0_out))
        t0_cost_usd = compute_usd_cost("deepseek", t0_in, t0_out)

        static_feats = extract_risk_features(c0.get("extracted_code", ""), ruff_cmd=ruff_cmd)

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
            nf = int(ev0.get("r0_num_failures", 0))
            ne = int(ev0.get("r0_num_errors", 0))
            failed_cnt = int(ev0.get("r0_failed_tests_count", max(1, nf + ne)))
            fail_ratio = float(ev0.get("r0_fail_ratio", failed_cnt / max(1, r0_tests_run) if r0_tests_run > 0 else 1.0))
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
                "r0_num_failures": nf,
                "r0_num_errors": ne,
                "r0_failed_tests_count": failed_cnt,
                "r0_fail_ratio": round(fail_ratio, 4),
            }

        def _extract_rep(rep_map, ev_map, model_alias: str):
            if r0_pass == 1:
                return 1, 1, 0, "skipped_c0_pass", 0, 0, 0, 0.0, 0.0, 0.0, 0, "skipped"
            if tid in rep_map and tid in ev_map:
                rr = rep_map[tid]
                re_ = ev_map[tid]
                rp = int(re_["repair_pass"])
                pin = int(rr.get("prompt_tokens", 0))
                pout = int(rr.get("completion_tokens", 0))
                ptot = int(rr.get("total_tokens", pin + pout))
                return (
                    1,
                    rp,
                    int(rp == 1),
                    str(re_.get("repair_status", "")),
                    pin,
                    pout,
                    ptot,
                    compute_usd_cost(model_alias, pin, pout),
                    float(rr.get("latency_sec", 0.0)),
                    float(re_.get("repair_eval_sec", 0.0)),
                    int(bool(rr.get("code_changed", True))),
                    str(rr.get("finish_reason", "")),
                )
            return 0, 0, 0, "missing", 0, 0, 0, 0.0, 0.0, 0.0, 0, "missing"

        q_vals = _extract_rep(q_rep_map, q_ev_map, "qwen")
        d_vals = _extract_rep(d_rep_map, d_ev_map, "deepseek")

        q_pass = q_vals[1]
        d_pass = d_vals[1]

        rows.append(
            {
                "task_id": tid,
                "c0_model_alias": "deepseek",
                "r0_pass": r0_pass,
                "needs_repair": int(r0_pass == 0),
                "r0_status": r0_status,
                "r0_tests_run": r0_tests_run,
                "r0_eval_sec": r0_eval_sec,
                "t0_prompt_tokens": t0_in,
                "t0_completion_tokens": t0_out,
                "t0_total_tokens": t0_tot,
                "t0_latency_sec": float(c0.get("latency_sec", 0.0)),
                "t0_cost_usd": t0_cost_usd,
                # 5 static code risk features + aux
                "syntax_valid": int(static_feats["syntax_valid"]),
                "cyclomatic_complexity": int(static_feats["cyclomatic_complexity"]),
                "cc_max": int(static_feats["cc_max"]),
                "loc": int(static_feats["loc"]),
                "total_lines": int(static_feats["total_lines"]),
                "ast_max_depth": int(static_feats["ast_max_depth"]),
                "external_api_calls": int(static_feats["external_api_calls"]),
                "num_imports": int(static_feats["num_imports"]),
                "ruff_warnings": int(static_feats["ruff_warnings"]),
                # CI error features
                **error_feats,
                # Qwen repair
                "qwen_evaluated": q_vals[0],
                "qwen_repair_pass": q_vals[1],
                "qwen_repaired": q_vals[2],
                "qwen_repair_status": q_vals[3],
                "qwen_prompt_tokens": q_vals[4],
                "qwen_completion_tokens": q_vals[5],
                "qwen_total_tokens": q_vals[6],
                "qwen_cost_usd": q_vals[7],
                "qwen_latency_sec": q_vals[8],
                "qwen_eval_sec": q_vals[9],
                "qwen_code_changed": q_vals[10],
                "qwen_finish_reason": q_vals[11],
                # DeepSeek repair
                "deepseek_evaluated": d_vals[0],
                "deepseek_repair_pass": d_vals[1],
                "deepseek_repaired": d_vals[2],
                "deepseek_repair_status": d_vals[3],
                "deepseek_prompt_tokens": d_vals[4],
                "deepseek_completion_tokens": d_vals[5],
                "deepseek_total_tokens": d_vals[6],
                "deepseek_cost_usd": d_vals[7],
                "deepseek_latency_sec": d_vals[8],
                "deepseek_eval_sec": d_vals[9],
                "deepseek_code_changed": d_vals[10],
                "deepseek_finish_reason": d_vals[11],
                # Complementarity
                "union_repair_pass": int(r0_pass == 1 or q_pass == 1 or d_pass == 1),
                "both_repaired": int(r0_pass == 0 and q_pass == 1 and d_pass == 1),
                "qwen_only_repaired": int(r0_pass == 0 and q_pass == 1 and d_pass == 0),
                "deepseek_only_repaired": int(r0_pass == 0 and q_pass == 0 and d_pass == 1),
                "neither_repaired": int(r0_pass == 0 and q_pass == 0 and d_pass == 0),
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(DATASET_CSV_PATH, index=False, encoding="utf-8-sig")

    fails = df[df["needs_repair"] == 1]
    n_all = len(df)
    n_fail = len(fails)
    c0_pass = int(df["r0_pass"].sum())
    q_fix = int(fails["qwen_repaired"].sum())
    d_fix = int(fails["deepseek_repaired"].sum())
    u_pass = int(df["union_repair_pass"].sum())
    print(
        f"\n[09_holdout] Saved Holdout-200 wide dataset ({n_all} tasks, {n_fail} failed C0) to: {DATASET_CSV_PATH}\n"
        f"  DeepSeek C0 Pass@1          : {c0_pass}/{n_all} ({100.0 * c0_pass / n_all:.2f}%)\n"
        f"  Always-Qwen-Repair Pass@1   : {c0_pass + q_fix}/{n_all} ({100.0 * (c0_pass + q_fix) / n_all:.2f}%) "
        f"[Fixed {q_fix}/{n_fail} = {100.0 * q_fix / max(1, n_fail):.1f}%]\n"
        f"  Always-DeepSeek-Repair Pass : {c0_pass + d_fix}/{n_all} ({100.0 * (c0_pass + d_fix) / n_all:.2f}%) "
        f"[Fixed {d_fix}/{n_fail} = {100.0 * d_fix / max(1, n_fail):.1f}%]\n"
        f"  Cascade Union (Qwen->DS)    : {u_pass}/{n_all} ({100.0 * u_pass / n_all:.2f}%) "
        f"[Both={int(fails['both_repaired'].sum())}, Qwen-only={int(fails['qwen_only_repaired'].sum())}, "
        f"DS-only={int(fails['deepseek_only_repaired'].sum())}]"
    )
    return DATASET_CSV_PATH


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 09: Disjoint Holdout-200 OOD pipeline.")
    parser.add_argument("--prepare-holdout", action="store_true")
    parser.add_argument("--n-sample", type=int, default=200)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--canonical-check", action="store_true")
    parser.add_argument("--gen-c0", action="store_true")
    parser.add_argument("--eval-c0", action="store_true")
    parser.add_argument("--repair-model", type=str, default=None)
    parser.add_argument("--exp-tag", type=str, default=None)
    parser.add_argument("--thinking", type=str, default=None)
    parser.add_argument("--eval-repair", type=str, nargs="*", default=None)
    parser.add_argument("--build-dataset", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--api-timeout", type=float, default=120.0)
    parser.add_argument("--max-tokens", type=int, default=4096)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.prepare_holdout:
        tasks = prepare_holdout_set(n_sample=args.n_sample, seed=args.seed)
    else:
        tasks = load_holdout_tasks()

    if args.canonical_check:
        run_canonical_check(tasks, timeout=args.timeout, workers=args.workers)
    if args.gen_c0:
        run_generate_c0(
            tasks,
            c0_model="deepseek",
            thinking="disabled",
            max_tokens=args.max_tokens,
            timeout=args.api_timeout,
            workers=args.workers,
            limit=args.limit,
        )
    if args.eval_c0:
        run_eval_c0(tasks, timeout=args.timeout, workers=args.workers, limit=args.limit)
    if args.repair_model:
        run_repair(
            tasks,
            repair_model=args.repair_model,
            exp_tag=args.exp_tag,
            thinking=args.thinking,
            max_tokens=args.max_tokens,
            timeout=args.api_timeout,
            workers=args.workers,
            limit=args.limit,
        )
    if args.eval_repair:
        run_eval_repair(tasks, exp_tags=args.eval_repair, timeout=args.timeout, workers=args.workers, limit=args.limit)
    if args.build_dataset:
        build_holdout_dataset(tasks)


if __name__ == "__main__":
    main()
