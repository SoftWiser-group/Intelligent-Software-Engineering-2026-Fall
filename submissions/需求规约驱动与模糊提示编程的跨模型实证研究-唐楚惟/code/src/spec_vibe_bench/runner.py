"""Batch runner, multi-model trace archive, offline evaluator, exact set-intersection metrics, and statistical tests."""

from __future__ import annotations

import csv
import itertools
import json
import math
import random
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from .api_client import DEFAULT_MODEL, OpenDesignClient
from .datasets import download_and_select_benchmarks
from .evaluators import eval_livecodebench, eval_orchid_bcb, get_excluded_case_indices
from .workflows import (
    ABLATION_ARMS,
    ALL_ARMS,
    ARMS,
    run_clarify_only,
    run_oracle_clear_spec,
    run_spec_driven,
    run_vibe_coding,
    run_vibe_plan_repair,
)


def _model_slug(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model.strip())


def load_selected_tasks(root: Path) -> list[dict[str, Any]]:
    path = root / "data" / "selected_tasks.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run `download` command first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _trace_path(root: Path, model: str, task_key: str, arm: str) -> Path:
    return root / "experiments" / "traces" / _model_slug(model) / f"{task_key}__{arm}.json"


def _iter_trace_files(root: Path) -> list[Path]:
    traces_dir = root / "experiments" / "traces"
    if not traces_dir.exists():
        return []
    return sorted(traces_dir.rglob("*.json"))


def run_single(
    task: dict[str, Any],
    arm: str,
    client: OpenDesignClient,
    trace_file: Path,
    *,
    oracle_client: OpenDesignClient | None = None,
    force: bool = False,
) -> dict[str, Any]:
    if trace_file.exists() and not force:
        existing = json.loads(trace_file.read_text(encoding="utf-8"))
        # Treat any evaluated trace (including EmptyCode terminal states) as completed unless --force
        if existing.get("evaluation") is not None:
            return existing

    if arm == "vibe_coding":
        res = run_vibe_coding(task, client)
    elif arm == "spec_driven":
        res = run_spec_driven(task, client, oracle_client=oracle_client)
    elif arm == "oracle_clear_spec":
        res = run_oracle_clear_spec(task, client)
    elif arm == "clarify_only":
        res = run_clarify_only(task, client, oracle_client=oracle_client)
    elif arm == "vibe_plan_repair":
        res = run_vibe_plan_repair(task, client)
    else:
        raise ValueError(f"Unknown arm: {arm}")

    trace_file.parent.mkdir(parents=True, exist_ok=True)
    trace_file.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return res


def run_experiments(
    root: Path,
    *,
    model: str = DEFAULT_MODEL,
    oracle_model: str = DEFAULT_MODEL,
    workers: int = 4,
    limit: int | None = None,
    force: bool = False,
    task_keys: list[str] | None = None,
    arms: list[str] | None = None,
) -> list[dict[str, Any]]:
    tasks = load_selected_tasks(root)
    if task_keys:
        wanted = set(task_keys)
        tasks = [t for t in tasks if t["task_key"] in wanted]
    if limit is not None:
        tasks = tasks[:limit]

    active_arms = tuple(arms) if arms else ARMS
    client = OpenDesignClient(model=model)
    oracle_client = client if oracle_model == model else OpenDesignClient(model=oracle_model)
    jobs: list[tuple[dict[str, Any], str, Path]] = []
    for t in tasks:
        for arm in active_arms:
            jobs.append((t, arm, _trace_path(root, model, t["task_key"], arm)))

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futs = {
            pool.submit(
                run_single,
                t,
                arm,
                client,
                tf,
                oracle_client=oracle_client,
                force=force,
            ): (t["task_key"], arm)
            for t, arm, tf in jobs
        }
        for fut in as_completed(futs):
            tk, arm = futs[fut]
            try:
                tr = fut.result()
            except Exception as exc:
                print(f"[ERROR] [{model}] {tk:30s} | {arm:17s} | {exc}")
                continue
            ev = tr["evaluation"]
            print(
                f"[DONE] [{model}] {tk:30s} | {arm:17s} | pass={ev['passed_tests']}/{ev['total_tests']} "
                f"({ev['task_passed']}) | tok={tr['total_usage']['total_tokens']} "
                f"(r={tr['total_usage'].get('reasoning_tokens', 0)}) | ${tr['total_usage']['cost_usd']:.5f}"
            )
            results.append(tr)

    summarize_traces(root)
    return results


def re_evaluate_archived(root: Path) -> list[dict[str, Any]]:
    """Deterministically re-run official tests offline against archived final_code (preserving original timings)."""
    tasks_by_key = {t["task_key"]: t for t in load_selected_tasks(root)}
    updated: list[dict[str, Any]] = []
    for tf in _iter_trace_files(root):
        tr = json.loads(tf.read_text(encoding="utf-8"))
        task = tasks_by_key.get(tr["task_key"])
        if not task:
            continue
        code = tr.get("final_code") or ""
        old_eval_sec = (tr.get("evaluation") or {}).get("wall_clock_sec")
        if task["benchmark"] == "Orchid-BCB":
            ev = eval_orchid_bcb(code, task["test_code"], timeout_sec=12.0)
        else:
            excl = get_excluded_case_indices(tr["task_key"])
            ev = eval_livecodebench(
                code,
                task["test_cases"],
                timeout_per_case=3.0,
                float_tol=1e-8,
                excluded_case_indices=excl,
            )
        ev_dict = ev.to_dict()
        ev_dict["offline_reeval_sec"] = ev_dict["wall_clock_sec"]
        if old_eval_sec is not None:
            ev_dict["wall_clock_sec"] = old_eval_sec
        tr["evaluation"] = ev_dict
        tf.write_text(json.dumps(tr, indent=2, ensure_ascii=False), encoding="utf-8")
        updated.append(tr)
    summarize_traces(root)
    return updated


def _exact_mcnemar_p(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value from discordant counts b (V- S+) and c (V+ S-)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return round(min(1.0, 2.0 * tail), 6)


def _exact_sign_flip_p(task_deltas: list[float]) -> float:
    """Exact two-sided paired sign-flip permutation p-value over non-zero task-cluster sums."""
    nz = [d for d in task_deltas if abs(d) > 1e-12]
    m = len(nz)
    if m == 0:
        return 1.0
    obs = abs(sum(nz))
    if m <= 20:
        ge = 0
        total = 1 << m
        for signs in itertools.product((-1.0, 1.0), repeat=m):
            if abs(sum(s * v for s, v in zip(signs, nz))) >= obs - 1e-12:
                ge += 1
        return round(ge / total, 6)
    rng = random.Random(20261127)
    iters = 50000
    ge = 0
    for _ in range(iters):
        tot = sum(v if rng.getrandbits(1) else -v for v in nz)
        if abs(tot) >= obs - 1e-12:
            ge += 1
    return round((ge + 1) / (iters + 1), 6)


def _cluster_bootstrap_ci(
    task_records: list[tuple[int, int, int, float, float]],
    *,
    iters: int = 10000,
    seed: int = 20261127,
) -> dict[str, list[float]]:
    """Task-clustered paired bootstrap 95% CIs for Micro and Task-Macro (Spec - Vibe) pp deltas."""
    n = len(task_records)
    if n == 0:
        return {"micro_delta_ci95_pp": [0.0, 0.0], "macro_delta_ci95_pp": [0.0, 0.0]}
    rng = random.Random(seed)
    micro_diffs: list[float] = []
    macro_diffs: list[float] = []
    for _ in range(iters):
        s_pass = 0
        v_pass = 0
        tot_t = 0
        m_diff = 0.0
        for _j in range(n):
            vp, sp, tt, vr, sr = task_records[rng.randrange(n)]
            v_pass += vp
            s_pass += sp
            tot_t += tt
            m_diff += sr - vr
        micro_diffs.append(100.0 * (s_pass - v_pass) / tot_t if tot_t else 0.0)
        macro_diffs.append(100.0 * m_diff / n)
    micro_diffs.sort()
    macro_diffs.sort()
    lo = int(0.025 * iters)
    hi = int(0.975 * iters)
    return {
        "micro_delta_ci95_pp": [round(micro_diffs[lo], 2), round(micro_diffs[hi], 2)],
        "macro_delta_ci95_pp": [round(macro_diffs[lo], 2), round(macro_diffs[hi], 2)],
    }


def _compute_statistical_tests(
    rows: list[dict[str, Any]], paired_tasks: list[dict[str, Any]], models_list: list[str]
) -> dict[str, Any]:
    """Compute exact McNemar, task-clustered sign-flip p-values, and cluster bootstrap 95% CIs."""
    stats: dict[str, Any] = {"by_model": {}, "pooled_clustered": {}}

    for m in models_list:
        m_paired = [p for p in paired_tasks if p["model"] == m]
        stats["by_model"][m] = {}
        for scope_name, pred in [
            ("overall", lambda _p: True),
            ("clarify", lambda p: p["benchmark"] != "Orchid-BCB"),
            ("orchid", lambda p: p["benchmark"] == "Orchid-BCB"),
        ]:
            sub = [p for p in m_paired if pred(p)]
            b = sum(1 for p in sub if (not p["vibe_passed"]) and p["spec_passed"])
            c = sum(1 for p in sub if p["vibe_passed"] and (not p["spec_passed"]))
            stats["by_model"][m][scope_name] = {
                "n_tasks": len(sub),
                "vibe_fail_spec_pass": b,
                "vibe_pass_spec_fail": c,
                "exact_mcnemar_p": _exact_mcnemar_p(b, c),
            }

    # Task-clustered pooled tests (group paired rows by task_key across models)
    by_task_arm: dict[tuple[str, str, str], dict[str, Any]] = {
        (r["model"], r["task_key"], r["arm"]): r for r in rows
    }
    for scope_name, pred in [
        ("overall", lambda _p: True),
        ("clarify", lambda p: p["benchmark"] != "Orchid-BCB"),
        ("orchid", lambda p: p["benchmark"] == "Orchid-BCB"),
    ]:
        sub_p = [p for p in paired_tasks if pred(p)]
        tasks_map: dict[str, list[dict[str, Any]]] = {}
        for p in sub_p:
            tasks_map.setdefault(p["task_key"], []).append(p)
        pass_deltas: list[float] = []
        boot_records: list[tuple[int, int, int, float, float]] = []
        for tk, plist in sorted(tasks_map.items()):
            td = sum((1.0 if p["spec_passed"] else 0.0) - (1.0 if p["vibe_passed"] else 0.0) for p in plist)
            pass_deltas.append(td)
            vp_sum = 0
            sp_sum = 0
            tt_sum = 0
            vr_sum = 0.0
            sr_sum = 0.0
            for p in plist:
                vr_row = by_task_arm[(p["model"], tk, "vibe_coding")]
                sr_row = by_task_arm[(p["model"], tk, "spec_driven")]
                vp_sum += vr_row["passed_tests"]
                sp_sum += sr_row["passed_tests"]
                tt_sum += vr_row["total_tests"]
                vr_sum += vr_row["pass_rate"]
                sr_sum += sr_row["pass_rate"]
            k_m = len(plist)
            boot_records.append((vp_sum, sp_sum, tt_sum, vr_sum / k_m, sr_sum / k_m))
        ci = _cluster_bootstrap_ci(boot_records)
        stats["pooled_clustered"][scope_name] = {
            "n_task_clusters": len(tasks_map),
            "n_model_task_pairs": len(sub_p),
            "exact_sign_flip_p": _exact_sign_flip_p(pass_deltas),
            **ci,
        }
    return stats


def _summarize_scope(sub_rows: list[dict[str, Any]], arms: tuple[str, ...] = ARMS) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for arm in arms:
        sub = [r for r in sub_rows if r["arm"] == arm]
        if not sub:
            continue
        n = len(sub)
        pas_tasks = sum(1 for r in sub if r["task_passed"])
        pas_tests = sum(r["passed_tests"] for r in sub)
        tot_tests = sum(r["total_tests"] for r in sub)
        macro_cov = 100.0 * sum(r["pass_rate"] for r in sub) / n
        rec_agent_r = [r["agent_reasoning_tokens"] for r in sub if r["agent_reasoning_tokens"] is not None]
        out[arm] = {
            "total_tasks": n,
            "passed_tasks": pas_tasks,
            "pass1_pct": round(100.0 * pas_tasks / n, 2),
            "passed_tests": pas_tests,
            "total_tests": tot_tests,
            "micro_cov_pct": round(100.0 * pas_tests / tot_tests, 2) if tot_tests else 0.0,
            "macro_cov_pct": round(macro_cov, 2),
            "avg_tokens": round(sum(r["total_tokens"] for r in sub) / n, 1),
            "avg_agent_tokens": round(sum(r["agent_tokens"] for r in sub) / n, 1),
            "avg_oracle_tokens": round(sum(r["oracle_tokens"] for r in sub) / n, 1),
            "avg_reasoning_tokens": round(sum(r["reasoning_tokens"] for r in sub) / n, 1),
            "avg_agent_reasoning_tokens": (
                round(sum(rec_agent_r) / len(rec_agent_r), 1) if rec_agent_r else None
            ),
            "avg_oracle_reasoning_tokens": round(
                sum(r["oracle_reasoning_tokens"] for r in sub) / n, 1
            ),
            "total_cost_usd": round(sum(r["total_cost_usd"] for r in sub), 6),
            "max_cost_usd": round(max(r["total_cost_usd"] for r in sub), 6),
            "avg_wall_clock_sec": round(sum(r["wall_clock_sec"] for r in sub) / n, 2),
        }
    return out


def _build_model_summary(
    model_rows: list[dict[str, Any]], model_paired: list[dict[str, Any]]
) -> dict[str, Any]:
    clarify_rows = [r for r in model_rows if r["benchmark"] != "Orchid-BCB"]
    orchid_rows = [r for r in model_rows if r["benchmark"] == "Orchid-BCB"]
    clarify_spec = [r for r in clarify_rows if r["arm"] == "spec_driven"]
    all_spec = [r for r in model_rows if r["arm"] == "spec_driven"]

    regs = [p for p in model_paired if p["ambiguity_regression"]]
    recs = [p for p in regs if p["spec_recovered_regression"]]
    spec_regs = [p for p in model_paired if p["spec_regression_vs_vibe"]]
    tkqr_vals = [float(r["tkqr"]) for r in clarify_spec if r["tkqr"] is not None]
    ora_vals = [float(r["ora"]) for r in clarify_spec if r["ora"] is not None]

    return {
        "total_runs": len(model_rows),
        "paired_tasks_count": len(model_paired),
        "overall": _summarize_scope(model_rows),
        "clarify": _summarize_scope(clarify_rows),
        "orchid": _summarize_scope(orchid_rows),
        "spec_valid_count": sum(1 for r in all_spec if r["spec_valid"] is True),
        "spec_total_count": len(all_spec),
        "total_cost_usd": round(sum(r["total_cost_usd"] for r in model_rows), 6),
        "ambiguity_regressions": len(regs),
        "spec_recovered_regressions": len(recs),
        "ambiguity_defect_tests": sum(p["ambiguity_defect_tests"] for p in model_paired),
        "spec_recovered_tests": sum(p["spec_recovered_tests"] for p in model_paired),
        "spec_new_pass_tests": sum(p["spec_new_pass_tests"] for p in model_paired),
        "spec_regressed_tests": sum(p["spec_regressed_tests"] for p in model_paired),
        "spec_net_test_delta": sum(p["spec_net_test_delta"] for p in model_paired),
        "spec_regression_vs_vibe": len(spec_regs),
        "over_spec_regressions": len(spec_regs),
        "clarify_mean_questions": (
            round(sum(r["questions_asked"] for r in clarify_spec) / len(clarify_spec), 4)
            if clarify_spec
            else 0.0
        ),
        "clarify_mean_tkqr": round(sum(tkqr_vals) / len(tkqr_vals), 4) if tkqr_vals else 0.0,
        "clarify_mean_ora": round(sum(ora_vals) / len(ora_vals), 4) if ora_vals else 0.0,
    }


def _exact_case_metrics(
    v_cases: list[dict[str, Any]],
    s_cases: list[dict[str, Any]],
    c_cases: list[dict[str, Any]],
    v_pass: int,
    s_pass: int,
    c_pass: int,
) -> tuple[int, int, int, int, int, bool]:
    """Compute exact per-case set intersections when case_results are available."""
    if v_cases and s_cases and c_cases:
        vm = {str(x["id"]): bool(x["passed"]) for x in v_cases}
        sm = {str(x["id"]): bool(x["passed"]) for x in s_cases}
        cm = {str(x["id"]): bool(x["passed"]) for x in c_cases}
        common = set(vm) & set(sm) & set(cm)
        if common:
            amb_def = sum(1 for cid in common if cm[cid] and (not vm[cid]))
            spec_rec = sum(1 for cid in common if cm[cid] and (not vm[cid]) and sm[cid])
            new_pass = sum(1 for cid in common if (not vm[cid]) and sm[cid])
            reg_fail = sum(1 for cid in common if vm[cid] and (not sm[cid]))
            return amb_def, spec_rec, new_pass, reg_fail, new_pass - reg_fail, True
    # Fallback scalar difference (legacy traces without case_results)
    amb_gap = max(0, c_pass - v_pass)
    rec = max(0, min(amb_gap, s_pass - v_pass))
    new_p = max(0, s_pass - v_pass)
    reg_f = max(0, v_pass - s_pass)
    return amb_gap, rec, new_p, reg_f, s_pass - v_pass, False


def summarize_traces(root: Path) -> dict[str, Any]:
    """Compute per-run summary CSV/JSON + exact set-intersection paired metrics + statistical tests."""
    rows: list[dict[str, Any]] = []
    by_model_task: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    cases_by_key: dict[tuple[str, str, str], list[dict[str, Any]]] = {}

    for tf in _iter_trace_files(root):
        tr = json.loads(tf.read_text(encoding="utf-8"))
        ev = tr.get("evaluation") or {}
        au = tr.get("agent_usage") or {}
        ou = tr.get("oracle_usage") or {}
        tu = tr.get("total_usage") or {}
        cm = tr.get("clarification_metrics") or {}
        model_name = str(tr.get("model", ""))
        oracle_model = str(
            tr.get("oracle_model")
            or (model_name if tr["arm"] == "spec_driven" else "")
        )
        # Distinguish unrecorded reasoning_tokens (legacy traces) from genuine 0
        has_agent_r = "reasoning_tokens" in au
        agent_r = int(au["reasoning_tokens"]) if has_agent_r else None
        oracle_r = int(ou.get("reasoning_tokens", 0))
        row = {
            "task_key": tr["task_key"],
            "benchmark": tr["benchmark"],
            "benchmark_task_id": tr["benchmark_task_id"],
            "ambiguity_type": tr.get("ambiguity_type", ""),
            "arm": tr["arm"],
            "model": model_name,
            "oracle_model": oracle_model,
            "task_passed": bool(ev.get("task_passed", False)),
            "passed_tests": int(ev.get("passed_tests", 0)),
            "total_tests": int(ev.get("total_tests", 0)),
            "pass_rate": float(ev.get("pass_rate", 0.0)),
            "failure_category": str(ev.get("failure_category", "")),
            "agent_tokens": int(au.get("total_tokens", 0)),
            "oracle_tokens": int(ou.get("total_tokens", 0)),
            "total_tokens": int(tu.get("total_tokens", 0)),
            "reasoning_tokens": int(tu.get("reasoning_tokens", 0)),
            "agent_reasoning_tokens": agent_r,
            "oracle_reasoning_tokens": oracle_r,
            "agent_cost_usd": float(au.get("cost_usd", 0.0)),
            "oracle_cost_usd": float(ou.get("cost_usd", 0.0)),
            "total_cost_usd": float(tu.get("cost_usd", 0.0)),
            "wall_clock_sec": float(tr.get("wall_clock_sec", 0.0)),
            "spec_valid": tr.get("spec_valid"),
            "questions_asked": len(tr.get("clarification_qa") or []),
            "tkqr": cm.get("tkqr"),
            "ora": cm.get("ora"),
        }
        rows.append(row)
        by_model_task.setdefault((model_name, tr["task_key"]), {})[tr["arm"]] = row
        cases_by_key[(model_name, tr["task_key"], tr["arm"])] = ev.get("case_results") or []

    paired_tasks: list[dict[str, Any]] = []
    for (model_name, tk), arms_map in sorted(by_model_task.items()):
        if all(a in arms_map for a in ARMS):
            v = arms_map["vibe_coding"]
            s = arms_map["spec_driven"]
            c = arms_map["oracle_clear_spec"]
            amb_reg = bool(c["task_passed"] and not v["task_passed"])
            amb_rec = bool(amb_reg and s["task_passed"])
            spec_reg = bool(v["task_passed"] and not s["task_passed"])
            amb_def, spec_rec_t, new_p, reg_f, net_d, exact_flag = _exact_case_metrics(
                cases_by_key[(model_name, tk, "vibe_coding")],
                cases_by_key[(model_name, tk, "spec_driven")],
                cases_by_key[(model_name, tk, "oracle_clear_spec")],
                v["passed_tests"],
                s["passed_tests"],
                c["passed_tests"],
            )
            paired_tasks.append(
                {
                    "model": model_name,
                    "task_key": tk,
                    "benchmark": v["benchmark"],
                    "ambiguity_type": v["ambiguity_type"],
                    "clear_passed": c["task_passed"],
                    "vibe_passed": v["task_passed"],
                    "spec_passed": s["task_passed"],
                    "ambiguity_regression": amb_reg,
                    "spec_recovered_regression": amb_rec,
                    "spec_regression_vs_vibe": spec_reg,
                    "over_spec_regression": spec_reg,
                    "ambiguity_defect_tests": amb_def,
                    "spec_recovered_tests": spec_rec_t,
                    "spec_new_pass_tests": new_p,
                    "spec_regressed_tests": reg_f,
                    "spec_net_test_delta": net_d,
                    "exact_case_intersection": exact_flag,
                }
            )

    main_rows = [r for r in rows if r["arm"] in ARMS]
    models_list = sorted({r["model"] for r in main_rows if r["model"]})
    by_model_summary = {
        m: _build_model_summary(
            [r for r in main_rows if r["model"] == m],
            [p for p in paired_tasks if p["model"] == m],
        )
        for m in models_list
    }
    ablation_summary: dict[str, Any] = {}
    for m in models_list:
        m_abl = [r for r in rows if r["model"] == m and r["arm"] in ABLATION_ARMS]
        if m_abl:
            ablation_summary[m] = {
                "overall": _summarize_scope(m_abl, arms=ABLATION_ARMS),
                "clarify": _summarize_scope([r for r in m_abl if r["benchmark"] != "Orchid-BCB"], arms=ABLATION_ARMS),
                "orchid": _summarize_scope([r for r in m_abl if r["benchmark"] == "Orchid-BCB"], arms=ABLATION_ARMS),
            }

    stat_tests = _compute_statistical_tests(main_rows, paired_tasks, models_list)

    summary_out = {
        "total_runs": len(main_rows),
        "total_runs_including_ablations": len(rows),
        "paired_tasks_count": len(paired_tasks),
        "models": models_list,
        "by_model_summary": by_model_summary,
        "ablation_summary": ablation_summary,
        "statistical_tests": stat_tests,
        "runs": main_rows,
        "ablation_runs": [r for r in rows if r["arm"] in ABLATION_ARMS],
        "paired_analysis": paired_tasks,
    }
    exp_dir = root / "experiments"
    exp_dir.mkdir(parents=True, exist_ok=True)
    (exp_dir / "metrics_summary.json").write_text(
        json.dumps(summary_out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    if rows:
        fieldnames = list(rows[0].keys())
        with (exp_dir / "metrics_summary.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    return summary_out


def replay_offline(root: Path, *, model_filter: str | None = None) -> None:
    summary_path = root / "experiments" / "metrics_summary.json"
    if not summary_path.exists():
        print("No experiments/metrics_summary.json found yet.")
        return
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    rows = data.get("runs") or []
    paired = data.get("paired_analysis") or []
    by_model = data.get("by_model_summary") or {}

    if model_filter:
        rows = [r for r in rows if r.get("model") == model_filter]
        paired = [p for p in paired if p.get("model") == model_filter]
        models_to_show = [model_filter] if model_filter in by_model else []
    else:
        models_to_show = data.get("models") or sorted(by_model.keys())

    print(
        f"Loaded {len(rows)} archived live runs across {len(models_to_show)} model(s) "
        f"/ {len(paired)} paired (model, task) evaluations:"
    )
    for m in models_to_show:
        ms = by_model[m]
        print(f"\n=== Model: {m} ({ms['total_runs']} runs, cost=${ms['total_cost_usd']:.4f}) ===")
        for scope_lbl, scope_key in [("Overall", "overall"), ("ClarifyCodeBench", "clarify"), ("Orchid-BCB", "orchid")]:
            sc = ms.get(scope_key) or {}
            print(f"  [{scope_lbl}]")
            for arm in ARMS:
                a = sc.get(arm)
                if not a:
                    continue
                ar = a.get("avg_agent_reasoning_tokens")
                r_str = "N/A" if ar is None else f"{ar:.0f}"
                print(
                    f"    - {arm:17s} (n={a['total_tasks']:2d}) | FinalPass={a['pass1_pct']:5.1f}% "
                    f"| Micro={a['passed_tests']:3d}/{a['total_tests']:3d} ({a['micro_cov_pct']:5.1f}%) "
                    f"| Macro={a['macro_cov_pct']:5.1f}% | AvgTok={a['avg_tokens']:7.0f} (agent_r={r_str}) "
                    f"| Cost=${a['total_cost_usd']:.4f}"
                )
        print(
            f"  Paired: AmbReg={ms['ambiguity_regressions']} SpecRecovered={ms['spec_recovered_regressions']} "
            f"| ExactDefectTests={ms['spec_recovered_tests']}/{ms['ambiguity_defect_tests']} "
            f"| NetTestDelta={ms['spec_net_test_delta']:+d} (+{ms['spec_new_pass_tests']}/-{ms['spec_regressed_tests']}) "
            f"| SpecRegVsVibe={ms['spec_regression_vs_vibe']} | TKQR={ms['clarify_mean_tkqr']:.3f} ORA={ms['clarify_mean_ora']:.3f}"
        )

    if len(models_to_show) > 1:
        print("\n=== Cross-Model Pooled Totals ===")
        for arm in ARMS:
            sub = [r for r in rows if r["arm"] == arm]
            if not sub:
                continue
            p1 = 100.0 * sum(1 for r in sub if r["task_passed"]) / len(sub)
            pas_t = sum(r["passed_tests"] for r in sub)
            tot_t = sum(r["total_tests"] for r in sub)
            cov = 100.0 * pas_t / tot_t if tot_t else 0.0
            macro = 100.0 * sum(r["pass_rate"] for r in sub) / len(sub)
            tok = sum(r["total_tokens"] for r in sub) / len(sub)
            cost = sum(r["total_cost_usd"] for r in sub)
            print(
                f"  - {arm:17s} (n={len(sub):3d}) | FinalPass={p1:5.1f}% | Micro={pas_t}/{tot_t} ({cov:5.1f}%) "
                f"| Macro={macro:5.1f}% | AvgTok={tok:7.0f} | TotalCost=${cost:.4f}"
            )
        st = (data.get("statistical_tests") or {}).get("pooled_clustered") or {}
        for sk in ("overall", "clarify", "orchid"):
            if sk in st:
                s = st[sk]
                print(
                    f"  Clustered [{sk:7s}]: sign_flip_p={s['exact_sign_flip_p']:.5f} "
                    f"| Micro95%CI={s['micro_delta_ci95_pp']} | Macro95%CI={s['macro_delta_ci95_pp']}"
                )


def ensure_downloaded(root: Path) -> dict[str, Any]:
    return download_and_select_benchmarks(root)
