"""Clean-Handoff Rollback (Scheme A & Scheme B) and multi-round prompt builder.

Implements the empirically verified cross-model escalation handoff mechanism:
  - strict_progress = (prev_tests_run > 0 and c0_tests_run > 0 and prev_failed < c0_failed)
                      or (c0_tests_run == 0 and prev_tests_run > 0)
  - If strict_progress is True:
      `keep_weak`: pass the weak model's improved code to the strong model.
  - If strict_progress is False:
      * Scheme A (`rollback_c0_with_notice`, default):
        Roll back code base and main CI feedback to clean Round 0 (C0), append ONLY a
        concise rollback notice + cleaned/truncated tail traceback of the weak model's last
        round (strictly <= 350 chars) + single-line attempt history summary. Strictly discard
        the weak model's modified code and explanatory prose.
      * Scheme B (`reset_clean_c0`, optional / `quality` preset):
        Clear the weak model's failure history text as well; strong model restarts cleanly
        from Round 0 (C0) alone.
"""

from __future__ import annotations

from typing import Any

from acr_service.core.ci_parser import clean_traceback_text

C0_GENERATION_SYSTEM_PROMPT = (
    "You are an expert Python software engineer. "
    "Solve the user's programming task carefully and accurately. "
    "Output a complete, self-contained Python solution wrapped inside a single "
    "```python ... ``` code block, including all required imports and the exact "
    "function signature requested."
)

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

ROLLBACK_WEAK_TRACE_MAX_CHARS = 350


def build_c0_generation_messages(task_prompt: str) -> list[dict[str, str]]:
    """Build Round 0 initial generation messages for weak-start C0 drafting."""
    return [
        {"role": "system", "content": C0_GENERATION_SYSTEM_PROMPT},
        {"role": "user", "content": task_prompt.strip()},
    ]


def has_strict_progress(c0_rec: dict[str, Any], prev_rec: dict[str, Any]) -> bool:
    """Strictly determine whether the weak model achieved verifiable test progress over C0."""
    c0_tests_run = int(c0_rec.get("tests_run", 0))
    c0_failed = int(c0_rec.get("failed_tests_count", 0))
    prev_tests_run = int(prev_rec.get("tests_run", 0))
    prev_failed = int(prev_rec.get("failed_tests_count", 0))

    return (
        (prev_tests_run > 0 and c0_tests_run > 0 and prev_failed < c0_failed)
        or (c0_tests_run == 0 and prev_tests_run > 0)
    )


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

    if int(best["round_idx"]) == int(latest["round_idx"]):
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


def determine_handoff(
    history: list[dict[str, Any]],
    is_first_escalation: bool,
    configured_policy: str = "rollback_c0_with_notice",
) -> tuple[str, dict[str, Any], bool, bool | None]:
    """Determine handoff mode, base record, reverted flag, and strict_progress.

    Returns:
      (handoff_mode, base_rec, reverted, strict_progress)
    """
    if not history:
        raise ValueError("history must contain at least Round 0 record.")

    if not is_first_escalation:
        base_rec, reverted = select_base_attempt(history)
        return "none", base_rec, reverted, None

    c0_rec = history[0]
    latest_rec = history[-1]

    # Direct escalation from Round 0 (e.g., probe_rounds=0) needs no weak-model rollback
    if int(latest_rec.get("round_idx", 0)) == int(c0_rec.get("round_idx", 0)):
        return "reset_clean_c0" if configured_policy == "reset_clean_c0" else "none", c0_rec, False, None

    strict_prog = has_strict_progress(c0_rec, latest_rec)
    if strict_prog:
        base_rec, reverted = select_base_attempt(history)
        return "keep_weak", base_rec, reverted, True

    policy = (configured_policy or "rollback_c0_with_notice").strip().lower()
    if policy == "keep_weak":
        base_rec, reverted = select_base_attempt(history)
        return "keep_weak", base_rec, reverted, False
    if policy == "reset_clean_c0":
        return "reset_clean_c0", c0_rec, True, False
    return "rollback_c0_with_notice", c0_rec, True, False


def _format_history_lines(history: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []
    for rec in history:
        r_idx = int(rec["round_idx"])
        cat = rec.get("error_category", "OtherRuntime")
        exc_type = rec.get("exception_type", "UnknownError")
        f_cnt = int(rec.get("failed_tests_count", 0))
        t_run = int(rec.get("tests_run", 0))
        prog = rec.get("progress_state", "same")
        mdl = rec.get("round_model_alias") or rec.get("model_name") or rec.get("model_role") or "c0"
        if r_idx == 0:
            lines.append(
                f"- Round 0 (C0 initial): {cat} ({exc_type}), failed_tests={f_cnt}/{t_run}"
            )
        else:
            changed = "changed" if int(rec.get("code_changed", 1)) == 1 else "unchanged"
            lines.append(
                f"- Round {r_idx} ({mdl}): {cat} ({exc_type}), failed_tests={f_cnt}/{t_run}, "
                f"progress={prog}, code={changed}"
            )
    return lines


def _format_single_line_history_summary(history: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for rec in history:
        r_idx = int(rec["round_idx"])
        cat = rec.get("error_category", "OtherRuntime")
        f_cnt = int(rec.get("failed_tests_count", 0))
        t_run = int(rec.get("tests_run", 0))
        prog = rec.get("progress_state", "same")
        if r_idx == 0:
            parts.append(f"R0(C0): {cat} {f_cnt}/{t_run}")
        else:
            parts.append(f"R{r_idx}(weak): {cat} {f_cnt}/{t_run} [{prog}]")
    return " -> ".join(parts)


def build_repair_prompt(
    task_prompt: str,
    history: list[dict[str, Any]],
    next_round_idx: int,
    is_first_escalation: bool = False,
    handoff_policy: str = "rollback_c0_with_notice",
    max_trace_chars: int = 1000,
) -> tuple[list[dict[str, str]], dict[str, Any], bool, str, bool | None]:
    """Assemble multi-round repair messages with Clean-Handoff Rollback support.

    Returns:
      (messages, base_rec, reverted, handoff_mode, strict_progress)
    """
    handoff_mode, base_rec, reverted, strict_prog = determine_handoff(
        history=history,
        is_first_escalation=is_first_escalation,
        configured_policy=handoff_policy,
    )
    latest_rec = history[-1]

    base_code = str(base_rec.get("extracted_code", base_rec.get("code", ""))).strip()
    base_trace = clean_traceback_text(
        str(base_rec.get("raw_error", "") or base_rec.get("cleaned_traceback", "")),
        max_chars=max_trace_chars,
    )

    # Scheme B (`reset_clean_c0`): Clear weak model's failure history completely; restart cleanly from C0.
    if handoff_mode == "reset_clean_c0":
        clean_history = [history[0]]
        history_block = "\n".join(_format_history_lines(clean_history))
        user_content = (
            f"### Task Specification\n"
            f"{task_prompt.strip()}\n\n"
            f"### Current Candidate Implementation (from Round 0, preparing Round {next_round_idx})\n"
            f"```python\n"
            f"{base_code}\n"
            f"```\n\n"
            f"### Latest CI Test Execution Feedback (Round 0)\n"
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
            f"Do NOT break unit tests that already pass. "
            f"Keep any explanation to at most 2-3 brief sentences and output the complete, self-contained "
            f"repaired Python code inside a single ```python ... ``` code block."
        )
        messages = [
            {"role": "system", "content": MULTIROUND_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]
        return messages, base_rec, reverted, handoff_mode, strict_prog

    # Scheme A (`rollback_c0_with_notice`, default):
    # Roll back code + main CI feedback to clean C0; attach ONLY concise rollback notice +
    # cleaned weak-model traceback tail (<= 350 chars) + single-line attempt history summary.
    # Strictly discard weak model's modified code and prose.
    if handoff_mode == "rollback_c0_with_notice":
        weak_trace_short = clean_traceback_text(
            str(latest_rec.get("raw_error", "") or latest_rec.get("cleaned_traceback", "")),
            max_chars=ROLLBACK_WEAK_TRACE_MAX_CHARS,
        )
        # Hard guard ensuring strictly <= 350 characters even if prefix pushed slightly
        if len(weak_trace_short) > ROLLBACK_WEAK_TRACE_MAX_CHARS:
            weak_trace_short = weak_trace_short[-ROLLBACK_WEAK_TRACE_MAX_CHARS:]
        single_line_history = _format_single_line_history_summary(history)

        rollback_section = (
            f"\n> **Clean-Handoff Rollback Notice**: Prior weak-model repair (Round {latest_rec['round_idx']}) "
            f"made no strict test progress "
            f"({latest_rec.get('error_category')}, failed_tests={latest_rec.get('failed_tests_count')}/"
            f"{latest_rec.get('tests_run')}). Rolled back to clean **Round 0 (C0)** code and CI trace "
            f"(weak-model code edits discarded).\n"
            f"> Brief failure tail of discarded weak Round {latest_rec['round_idx']} (avoid repeating):\n"
            f"```text\n{weak_trace_short}\n```\n"
        )

        user_content = (
            f"### Task Specification\n"
            f"{task_prompt.strip()}\n\n"
            f"### Current Candidate Implementation (from Round 0, preparing Round {next_round_idx})\n"
            f"{rollback_section}"
            f"```python\n"
            f"{base_code}\n"
            f"```\n\n"
            f"### Latest CI Test Execution Feedback (Round 0)\n"
            f"- Test Status: {base_rec.get('status', 'fail')}\n"
            f"- Error Category: {base_rec.get('error_category')} ({base_rec.get('exception_type')})\n"
            f"- Failed Tests: {base_rec.get('failed_tests_count')} / {base_rec.get('tests_run')} "
            f"(failed test: {base_rec.get('failed_test_name', 'unknown')})\n"
            f"- Traceback (concise tail):\n"
            f"```text\n"
            f"{base_trace}\n"
            f"```\n\n"
            f"### Prior Attempt History\n"
            f"- Summary: {single_line_history}\n\n"
            f"Instructions for Round {next_round_idx}: Fix the root cause of the failure above starting "
            f"from clean Round 0 (C0). Avoid repeating previously ineffective edits, and do NOT break "
            f"unit tests that already pass. Keep any explanation to at most 2-3 brief sentences and "
            f"output the complete, self-contained repaired Python code inside a single ```python ... ``` code block."
        )
        messages = [
            {"role": "system", "content": MULTIROUND_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]
        return messages, base_rec, reverted, handoff_mode, strict_prog

    # Normal intra-model round OR `keep_weak` (strict progress achieved):
    history_block = "\n".join(_format_history_lines(history))
    rollback_section = ""
    if reverted:
        latest_trace_short = clean_traceback_text(
            str(latest_rec.get("raw_error", "") or latest_rec.get("cleaned_traceback", "")),
            max_chars=ROLLBACK_WEAK_TRACE_MAX_CHARS,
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
        f"{task_prompt.strip()}\n\n"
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
    return messages, base_rec, reverted, handoff_mode, strict_prog
