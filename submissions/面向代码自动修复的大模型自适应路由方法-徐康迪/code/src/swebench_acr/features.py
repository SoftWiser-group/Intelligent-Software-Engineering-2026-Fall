"""Repo-Aware Zero-Token Feature Extraction (17D Legacy + 23D Repo) & Multi-File Clean-Handoff Prompts."""

from __future__ import annotations

import math
import re
from typing import Any

import numpy as np

from acr_service.core.ci_parser import (
    FEATURE_NAMES_17,
    clean_traceback_text,
    compute_ci_diagnostics,
    compute_progress_features,
    extract_feature_map,
)

REPO_FEATURE_NAMES_23: list[str] = [
    # Core CI & cross-round signals (16 shared with 17D, dropping `has_task_func_frame`)
    "error_is_assertion",
    "error_is_timeout_or_import",
    "is_import_err",
    "is_type_err",
    "failed_tests_count",
    "tests_run",
    "fail_ratio",
    "raw_error_len",
    "traceback_depth",
    "round_idx",
    "delta_failed_tests",
    "stagnation_rounds",
    "code_changed",
    "progress_better",
    "progress_worse",
    "trans_assert_to_assert",
    # 7 Zero-Token Multi-File Repository Signals
    "patch_apply_or_syntax_err",
    "files_touched_log1p",
    "diff_lines_log1p",
    "repro_passed",
    "p2p_regression_log1p",
    "patch_traceback_overlap",
    "file_churn_jaccard",
]

_TRACE_PY_FILE_RE = re.compile(r'File\s+"([^"]+\.py)"|([A-Za-z0-9_./\\-]+\.py):\d+:')


def compute_patch_traceback_overlap(raw_error: str, modified_files: list[str]) -> float:
    """Fraction of modified repository files referenced in the latest failure traceback."""
    if not modified_files or not raw_error:
        return 0.0
    mod_norm = [m.replace("\\", "/").lower() for m in modified_files]
    trace_paths: set[str] = set()
    for m1, m2 in _TRACE_PY_FILE_RE.findall(raw_error):
        raw_p = (m1 or m2).replace("\\", "/").lower()
        if "site-packages" in raw_p or ".cache_d" in raw_p or "acr_repro_" in raw_p:
            continue
        trace_paths.add(raw_p)
    if not trace_paths:
        return 0.0

    hits = 0
    for mf in mod_norm:
        if any(tp.endswith(mf) or mf.endswith(tp) for tp in trace_paths):
            hits += 1
    return round(hits / float(len(mod_norm)), 4)


def compute_file_churn_jaccard(prev_files: list[str], curr_files: list[str]) -> float:
    """Jaccard distance in [0, 1] between consecutive rounds' modified file sets (`1.0` = total thrash)."""
    s1 = {f.replace("\\", "/") for f in (prev_files or [])}
    s2 = {f.replace("\\", "/") for f in (curr_files or [])}
    if not s1 and not s2:
        return 0.0
    if not s1 or not s2:
        return 1.0
    union = len(s1 | s2)
    inter = len(s1 & s2)
    return round(1.0 - (inter / float(max(1, union))), 4)


def build_round_diagnostics_and_features(
    prev_rec: dict[str, Any] | None,
    internal_passed: int,
    status: str,
    raw_error: str,
    tests_run: int,
    failed_tests_count: int,
    repro_passed: int,
    p2p_regression_count: int,
    patch_meta: dict[str, Any],
    git_diff: str,
) -> dict[str, Any]:
    """Build unified diagnostic & progress dict supporting BOTH Legacy-17D and Repo-23D routers."""
    ci_status = "syntax_error" if status in {"syntax_error", "patch_apply_error"} else status
    diag = compute_ci_diagnostics(
        passed=internal_passed,
        status=ci_status,
        raw_error=raw_error,
        tests_run=tests_run,
        num_failures=failed_tests_count,
        num_errors=0,
    )
    prev_diff = str(prev_rec.get("git_diff", "")) if prev_rec else ""
    prog = compute_progress_features(
        prev_rec=prev_rec,
        curr_diag=diag,
        curr_passed=internal_passed,
        curr_code=git_diff,
        source_code=prev_diff,
    )
    # Penalize regression introduction in progress_state
    if p2p_regression_count > 0 and int(internal_passed) == 0:
        prog["progress_state"] = "worse"
        prev_stag = int(prev_rec.get("stagnation_rounds", 0)) if prev_rec else 0
        prog["stagnation_rounds"] = prev_stag + 1

    mod_files: list[str] = list(patch_meta.get("modified_files", []))
    prev_files: list[str] = list(prev_rec.get("modified_files", [])) if prev_rec else []
    overlap = compute_patch_traceback_overlap(raw_error, mod_files)
    churn = 0.0 if prev_rec is None else compute_file_churn_jaccard(prev_files, mod_files)

    return {
        **diag,
        **prog,
        "patch_apply_failed": int(patch_meta.get("patch_apply_failed", 0)),
        "syntax_error": int(patch_meta.get("syntax_error", 0)),
        "modified_files": mod_files,
        "files_touched_count": int(patch_meta.get("files_touched_count", len(mod_files))),
        "hunks_count": int(patch_meta.get("hunks_count", 0)),
        "diff_lines_total": int(patch_meta.get("diff_lines_total", 0)),
        "repro_passed": int(repro_passed),
        "p2p_regression_count": int(p2p_regression_count),
        "patch_traceback_overlap": overlap,
        "file_churn_jaccard": churn,
    }


def extract_repo_feature_map(state_rec: dict[str, Any], decision_round_idx: int) -> dict[str, float]:
    """Return full feature dictionary covering both `FEATURE_NAMES_17` and `REPO_FEATURE_NAMES_23`."""
    fmap = extract_feature_map(state_rec, round_idx=decision_round_idx)
    patch_err = int(state_rec.get("patch_apply_failed", 0)) or int(state_rec.get("syntax_error", 0))
    fmap["patch_apply_or_syntax_err"] = float(1 if patch_err else 0)
    fmap["files_touched_log1p"] = float(math.log1p(max(0.0, float(state_rec.get("files_touched_count", 0)))))
    fmap["diff_lines_log1p"] = float(math.log1p(max(0.0, float(state_rec.get("diff_lines_total", 0)))))
    fmap["repro_passed"] = float(int(state_rec.get("repro_passed", 0)))
    fmap["p2p_regression_log1p"] = float(math.log1p(max(0.0, float(state_rec.get("p2p_regression_count", 0)))))
    fmap["patch_traceback_overlap"] = float(state_rec.get("patch_traceback_overlap", 0.0))
    fmap["file_churn_jaccard"] = float(state_rec.get("file_churn_jaccard", 0.0))
    return fmap


def extract_feature_vector(
    state_rec: dict[str, Any],
    decision_round_idx: int,
    feature_names: list[str] | None = None,
) -> np.ndarray:
    names = feature_names if feature_names is not None else REPO_FEATURE_NAMES_23
    fmap = extract_repo_feature_map(state_rec, decision_round_idx)
    return np.array([float(fmap.get(k, 0.0)) for k in names], dtype=float)


# ---------------------------------------------------------------------------
# Multi-File Strict Progress & Git Clean-Handoff Prompt Construction
# ---------------------------------------------------------------------------

MULTIFILE_PATCH_SYSTEM_PROMPT = (
    "You are a senior Python software engineer fixing a real repository bug across one or more files.\n"
    "Inspect the GitHub issue description, the verbatim repository source excerpts, and any CI test feedback.\n"
    "Output your fix strictly using one or more `SEARCH/REPLACE` blocks in this exact format:\n\n"
    "### FILE: relative/path/to/file.py\n"
    "<<<<<<< SEARCH\n"
    "exact existing lines copied verbatim from the file\n"
    "=======\n"
    "updated replacement lines\n"
    ">>>>>>> REPLACE\n\n"
    "Critical Rules:\n"
    "1. Every `<<<<<<< SEARCH` block MUST match the existing file lines character-for-character (including indentation). "
    "Include 3-5 unchanged context lines around your edit so the location is unique, and ensure `REPLACE` actually modifies the code (never identical to `SEARCH`).\n"
    "2. Coordinate changes across ALL affected files/callers/callees when fixing cross-module interfaces, "
    "and do NOT break existing passing tests.\n"
    "3. Do NOT modify test files; fix only repository source code.\n"
    "4. Do NOT write lengthy chain-of-thought essays before the patch: write AT MOST 2 short sentences stating the root cause, "
    "then IMMEDIATELY output the `### FILE:` and `<<<<<<< SEARCH ... ======= ... >>>>>>> REPLACE` blocks so output is never truncated."
)


def has_repo_strict_progress(c0_rec: dict[str, Any], latest_rec: dict[str, Any]) -> bool:
    """Multi-file strict progress: clean patch + ZERO regressions + strictly improved internal CI over C0."""
    if int(latest_rec.get("patch_apply_failed", 0)) == 1 or int(latest_rec.get("syntax_error", 0)) == 1:
        return False
    if int(latest_rec.get("p2p_regression_count", 0)) > 0:
        return False

    c0_broken = int(c0_rec.get("patch_apply_failed", 0)) == 1 or int(c0_rec.get("syntax_error", 0)) == 1
    if c0_broken and int(latest_rec.get("tests_run", 0)) > 0:
        return True

    c0_repro = int(c0_rec.get("repro_passed", 0))
    lat_repro = int(latest_rec.get("repro_passed", 0))
    if lat_repro > c0_repro:
        return True

    c0_fail = int(c0_rec.get("failed_tests_count", 999))
    lat_fail = int(latest_rec.get("failed_tests_count", 999))
    return lat_repro == c0_repro and int(latest_rec.get("tests_run", 0)) > 0 and lat_fail < c0_fail


def select_best_prior_repo_attempt(history: list[dict[str, Any]]) -> tuple[dict[str, Any], bool]:
    """Pick latest attempt unless it failed patch application, broke syntax, or introduced regressions."""
    latest = history[-1]

    def _rank_key(r: dict[str, Any]) -> tuple[int, int, int, int, int, int]:
        passed = 0 if int(r.get("passed", 0)) == 1 else 1
        broken = int(r.get("patch_apply_failed", 0)) + int(r.get("syntax_error", 0))
        regs = int(r.get("p2p_regression_count", 0))
        repro_bad = 1 - int(r.get("repro_passed", 0))
        fails = int(r.get("failed_tests_count", 999))
        return (passed, broken, regs, repro_bad, fails, -int(r.get("round_idx", 0)))

    valid_candidates = [
        r for r in history if int(r.get("patch_apply_failed", 0)) == 0 and int(r.get("syntax_error", 0)) == 0
    ]
    if not valid_candidates:
        return latest, False

    best = min(valid_candidates, key=_rank_key)
    if int(best["round_idx"]) == int(latest["round_idx"]):
        return latest, False

    latest_broken = int(latest.get("patch_apply_failed", 0)) == 1 or int(latest.get("syntax_error", 0)) == 1
    latest_regressed = int(latest.get("p2p_regression_count", 0)) > int(best.get("p2p_regression_count", 0))
    latest_much_worse = int(latest.get("failed_tests_count", 0)) >= int(best.get("failed_tests_count", 0)) + 2
    if latest_broken or latest_regressed or latest_much_worse:
        return best, True
    return latest, False


def build_c0_repo_messages(
    repo: str,
    problem_statement: str,
    verbatim_files_context: str,
    repro_initial_output: str,
) -> list[dict[str, str]]:
    repro_sec = ""
    if repro_initial_output.strip():
        trimmed = clean_traceback_text(repro_initial_output, max_chars=700)
        repro_sec = f"\n### Confirmed Bug Reproduction Output on Unpatched Base Commit\n```text\n{trimmed}\n```\n"

    user_content = (
        f"### Repository: `{repo}`\n\n"
        f"### GitHub Issue Specification\n{problem_statement.strip()[:6000]}\n"
        f"{repro_sec}\n"
        f"### Localized Verbatim Repository Source Files (Unpatched Base Commit)\n"
        f"{verbatim_files_context}\n\n"
        f"Produce the minimal, root-cause multi-file (or single-file) fix using `### FILE: <path>` "
        f"and `<<<<<<< SEARCH ... ======= ... >>>>>>> REPLACE` blocks."
    )
    return [
        {"role": "system", "content": MULTIFILE_PATCH_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def _format_repo_attempt_line(rec: dict[str, Any]) -> str:
    r_idx = int(rec.get("round_idx", 0))
    mdl = rec.get("model_role", "weak")
    files = rec.get("modified_files") or []
    f_str = ", ".join(files[:3]) + ("..." if len(files) > 3 else "") if files else "none (apply failed)"
    st = rec.get("status", "fail")
    repro_ok = int(rec.get("repro_passed", 0))
    regs = int(rec.get("p2p_regression_count", 0))
    fails = int(rec.get("failed_tests_count", 0))
    trun = int(rec.get("tests_run", 0))
    return (
        f"R{r_idx}({mdl}): status={st}, files=[{f_str}], repro_pass={repro_ok}, "
        f"p2p_regressions={regs}, failed={fails}/{trun}"
    )


def build_multifile_repair_messages(
    repo: str,
    problem_statement: str,
    current_verbatim_context: str,
    base_git_diff: str,
    ci_feedback_rec: dict[str, Any],
    history: list[dict[str, Any]],
    next_round_idx: int,
    handoff_mode: str = "none",
    repro_initial_output: str = "",
) -> list[dict[str, str]]:
    """Construct next-round repair prompt supporting `rollback_base_with_notice`, `reset_clean_base`, and `keep_weak`."""
    latest = history[-1]

    if handoff_mode == "reset_clean_base":
        return build_c0_repo_messages(
            repo=repo,
            problem_statement=problem_statement,
            verbatim_files_context=current_verbatim_context,
            repro_initial_output=repro_initial_output,
        )

    if handoff_mode == "rollback_base_with_notice":
        weak_tail = clean_traceback_text(str(latest.get("raw_error", "")), max_chars=350)
        summary_line = " -> ".join(_format_repo_attempt_line(r) for r in history)
        repro_sec = ""
        if repro_initial_output.strip():
            repro_sec = (
                f"\n### Baseline Reproduction Traceback on Unpatched Base Commit\n"
                f"```text\n{clean_traceback_text(repro_initial_output, max_chars=700)}\n```\n"
            )
        notice = (
            f"> **Git Clean-Handoff Rollback Notice**: Prior weak-model edits made no strict progress "
            f"or introduced regressions ({_format_repo_attempt_line(latest)}). "
            f"Workspace has been `git reset --hard` back to clean **base_commit** (all weak-model file edits discarded).\n"
            f"> Discarded weak attempt summary (avoid repeating this dead-end): `{summary_line}`\n"
            f"> Brief failure tail from discarded weak edit:\n```text\n{weak_tail}\n```\n"
        )
        user_content = (
            f"### Repository: `{repo}` (Preparing Round {next_round_idx} from Clean Base Commit)\n\n"
            f"### GitHub Issue Specification\n{problem_statement.strip()[:6000]}\n\n"
            f"{notice}"
            f"{repro_sec}\n"
            f"### Verbatim Repository Source Files (Clean Base Commit)\n"
            f"{current_verbatim_context}\n\n"
            f"Instructions for Round {next_round_idx}: Starting cleanly from `base_commit`, diagnose the true "
            f"root cause across the source files above, avoid the discarded weak attempt's dead-end, and output "
            f"`### FILE: <path>` + `<<<<<<< SEARCH ... ======= ... >>>>>>> REPLACE` blocks."
        )
        return [
            {"role": "system", "content": MULTIFILE_PATCH_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    # Standard iterative continuation (`none` or `keep_weak`)
    ci_trace = clean_traceback_text(str(ci_feedback_rec.get("raw_error", "")), max_chars=1100)
    history_lines = "\n".join(f"- {_format_repo_attempt_line(r)}" for r in history)
    diff_section = ""
    if base_git_diff.strip():
        trimmed_diff = base_git_diff[:3500] + ("\n...[diff truncated]" if len(base_git_diff) > 3500 else "")
        diff_section = (
            f"### Active Workspace `git diff` vs `base_commit` (currently applied to the files below)\n"
            f"```diff\n{trimmed_diff}\n```\n\n"
        )

    user_content = (
        f"### Repository: `{repo}` (Preparing Round {next_round_idx})\n\n"
        f"### GitHub Issue Specification\n{problem_statement.strip()[:5500]}\n\n"
        f"{diff_section}"
        f"### Current Verbatim Source Files in Workspace (match your `SEARCH` blocks against THESE lines!)\n"
        f"{current_verbatim_context}\n\n"
        f"### Latest Internal CI Feedback\n"
        f"- Status: {ci_feedback_rec.get('status')} | Error Category: {ci_feedback_rec.get('error_category')} "
        f"({ci_feedback_rec.get('exception_type')})\n"
        f"- Reproduction Script Passed: {ci_feedback_rec.get('repro_passed')} | "
        f"Existing Repo Regressions Introduced: {ci_feedback_rec.get('p2p_regression_count')}\n"
        f"- Failed Internal Checks: {ci_feedback_rec.get('failed_tests_count')} / {ci_feedback_rec.get('tests_run')}\n"
        f"- Traceback:\n```text\n{ci_trace}\n```\n\n"
        f"### Prior Attempt History\n{history_lines}\n\n"
        f"Instructions for Round {next_round_idx}: Fix the remaining failure or regression above. "
        f"Remember that `<<<<<<< SEARCH` blocks are applied against the **Current Verbatim Source Files in Workspace** "
        f"shown above. Output `### FILE: <path>` + `<<<<<<< SEARCH ... ======= ... >>>>>>> REPLACE` blocks."
    )
    return [
        {"role": "system", "content": MULTIFILE_PATCH_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
