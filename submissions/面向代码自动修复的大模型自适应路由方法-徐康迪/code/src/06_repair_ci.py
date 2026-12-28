"""Stage 06 (Phase 3 / B2): Execution-Guided CI Repair for failed C0 solutions.

Reads initial C0 code (`data/raw_c0_{c0_model}.jsonl`) and Phase 1/2 unit-test
evaluation logs (`data/eval_{c0_model}.jsonl`), filters strictly to failed tasks
(`r0_pass == 0`, e.g., 103/148 for DeepSeek C0), deterministically parses and
cleans the CI traceback (`parse_error_signature`), and invokes a target repair
model (e.g., lightweight `qwen` or strong `deepseek`) to produce repaired code.

Persists repair logs to `data/repair_{exp_tag}.jsonl` with checkpoint/resume by
`task_id`, `--limit N` smoke testing, and concurrent `--workers` execution.
Never modifies or overwrites any Phase 1/2 files.
"""

from __future__ import annotations

import argparse
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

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
)

# Canonical 8-class error taxonomy for RQ1/RQ2/RQ3 analysis
ERROR_CATEGORIES = (
    "AssertionError",
    "ValueError",
    "TypeError",
    "AttributeError",
    "KeyError",
    "ImportError",
    "Timeout",
    "OtherRuntime",
)

_CANONICAL_EXCEPTIONS: dict[str, str] = {
    "AssertionError": "AssertionError",
    "ValueError": "ValueError",
    "TypeError": "TypeError",
    "AttributeError": "AttributeError",
    "KeyError": "KeyError",
    "ImportError": "ImportError",
    "ModuleNotFoundError": "ImportError",
}

_EXC_LINE_RE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Warning|NotFound|Exit|Failure))\s*:",
    re.MULTILINE,
)
_TEST_HEADER_RE = re.compile(r"(?:__test__|test__)\.TestCases\.([A-Za-z0-9_]+)\s*:")
_TEST_FRAME_RE = re.compile(
    r'File\s+"__test__\.py",\s+line\s+\d+,\s+in\s+(test_[A-Za-z0-9_]+|run_test_[A-Za-z0-9_]+)'
)
_SITE_PKG_PATH_RE = re.compile(
    r'[A-Za-z]:\\[^"\r\n]*?\\site-packages\\|/[^"\r\n]*?/site-packages/',
    re.IGNORECASE,
)
_VENV_LIB_PATH_RE = re.compile(
    r'[A-Za-z]:\\[^"\r\n]*?\\\.venv\\Lib\\|/[^"\r\n]*?/\.venv/lib/python[0-9.]+/',
    re.IGNORECASE,
)

REPAIR_SYSTEM_PROMPT = (
    "You are a senior Python software engineer fixing a failing implementation "
    "based on CI unit-test execution feedback.\n"
    "Inspect the task specification, the failing implementation (C0), and the "
    "unit-test failure traceback, then fix the root cause cleanly:\n"
    "1. Satisfy every requirement in the task specification (return types, edge cases, "
    "exceptions, formatting, and third-party library usage);\n"
    "2. Fix the root cause revealed by the traceback — do NOT hardcode test values or "
    "bypass checks;\n"
    "3. Preserve the exact function signature and include all required imports.\n\n"
    "Be concise: do NOT write long step-by-step essays or self-debates. Output at most "
    "2-3 brief sentences summarizing the fix (or no prose at all), followed immediately by "
    "the complete, self-contained repaired Python code inside a single ```python ... ``` code block."
)


def _clean_traceback_text(raw_error: str, max_chars: int = 1000) -> str:
    """Deterministically normalize and trim a CI traceback to <= max_chars."""
    if not raw_error:
        return ""

    text = raw_error.replace("\r\n", "\n").replace("\r", "\n")
    # Shorten noisy absolute virtualenv/site-packages paths for cleaner prompts
    text = _SITE_PKG_PATH_RE.sub("<site-packages>/", text)
    text = _VENV_LIB_PATH_RE.sub("<stdlib>/", text)

    # Drop purely decorative caret-only highlight lines (e.g., "     ^^^^^^")
    cleaned_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and set(stripped) <= {"^", "~", " "}:
            continue
        cleaned_lines.append(line.rstrip())

    # Collapse consecutive blank lines
    compact_lines: list[str] = []
    prev_blank = False
    for line in cleaned_lines:
        is_blank = not line.strip()
        if is_blank and prev_blank:
            continue
        compact_lines.append(line)
        prev_blank = is_blank

    cleaned = "\n".join(compact_lines).strip()
    if len(cleaned) <= max_chars:
        return cleaned

    # Keep tail (most informative: final frame + exception message), preferring a clean line boundary
    prefix = "...[truncated]\n"
    budget = max(100, max_chars - len(prefix))
    tail = cleaned[-budget:]
    nl_pos = tail.find("\n")
    if 0 < nl_pos < budget // 3:
        tail = tail[nl_pos + 1 :]
    return prefix + tail.lstrip("\n")


def parse_error_signature(
    r0_status: str,
    r0_error: str,
    max_trace_chars: int = 1000,
) -> dict[str, Any]:
    """Deterministically extract structured error metadata and concise traceback.

    Returns a dictionary containing:
      - error_category: AssertionError | ValueError | TypeError | AttributeError |
                        KeyError | ImportError | Timeout | OtherRuntime
      - exception_type: Concrete exception class name (e.g., FileNotFoundError)
      - failed_test_name: Failing unittest method name (or 'unknown')
      - cleaned_traceback: Concise cleaned tail traceback (<= max_trace_chars)
      - raw_error_len, traceback_lines, traceback_depth, has_task_func_frame
      - error_is_assertion, error_is_runtime, error_is_timeout_or_import
    """
    status = (r0_status or "").strip().lower()
    err = r0_error or ""

    # 1. Determine error_category & concrete exception_type
    if status == "timeout" or "Timed out after" in err:
        error_category = "Timeout"
        exception_type = "TimeoutError"
    elif status == "syntax_error":
        error_category = "OtherRuntime"
        exception_type = "SyntaxError"
    else:
        exc_matches = _EXC_LINE_RE.findall(err)
        if exc_matches:
            raw_exc = exc_matches[-1].split(".")[-1]
            exception_type = raw_exc
            error_category = _CANONICAL_EXCEPTIONS.get(raw_exc, "OtherRuntime")
        elif (
            "AssertionError" in err
            or "Lists differ:" in err
            or "First differing element" in err
            or " != " in err
        ):
            exception_type = "AssertionError"
            error_category = "AssertionError"
        else:
            exception_type = "UnknownError"
            error_category = "OtherRuntime"

    # 2. Extract failing unittest method name
    failed_test_name = "unknown"
    m_hdr = _TEST_HEADER_RE.search(err)
    if m_hdr:
        failed_test_name = m_hdr.group(1)
    else:
        frame_matches = _TEST_FRAME_RE.findall(err)
        if frame_matches:
            failed_test_name = frame_matches[-1]

    # 3. Clean & bound traceback tail
    cleaned_trace = _clean_traceback_text(err, max_chars=max_trace_chars)

    # 4. Deterministic traceback complexity signals (zero token cost)
    non_empty_lines = [ln for ln in err.splitlines() if ln.strip()]
    traceback_depth = len(re.findall(r'File\s+"[^"]+",\s+line\s+\d+', err))
    has_task_func_frame = int("in task_func" in err)

    return {
        "error_category": error_category,
        "exception_type": exception_type,
        "failed_test_name": failed_test_name,
        "cleaned_traceback": cleaned_trace,
        "raw_error_len": len(err),
        "cleaned_trace_len": len(cleaned_trace),
        "traceback_lines": len(non_empty_lines),
        "traceback_depth": traceback_depth,
        "has_task_func_frame": has_task_func_frame,
        "error_is_assertion": int(error_category == "AssertionError"),
        "error_is_runtime": int(error_category != "AssertionError"),
        "error_is_timeout_or_import": int(error_category in {"Timeout", "ImportError"}),
    }


def build_repair_messages(
    instruct_prompt: str,
    c0_code: str,
    r0_status: str,
    error_sig: dict[str, Any],
) -> list[dict[str, str]]:
    """Construct Execution-Guided Repair messages from spec, C0, and parsed CI error."""
    user_content = (
        "### Task Specification\n"
        f"{instruct_prompt.strip()}\n\n"
        "### Failing Implementation (C0)\n"
        "```python\n"
        f"{c0_code.strip()}\n"
        "```\n\n"
        "### CI Test Execution Feedback\n"
        f"- Test Status: {r0_status}\n"
        f"- Error Category: {error_sig['error_category']} ({error_sig['exception_type']})\n"
        f"- Failed Test: {error_sig['failed_test_name']}\n"
        "- Traceback (concise tail):\n"
        "```text\n"
        f"{error_sig['cleaned_traceback']}\n"
        "```\n\n"
        "Fix the root cause of the test failure above so the implementation satisfies the full "
        "task specification and passes all unit tests. Keep any explanation to at most 2-3 "
        "short sentences and return the complete self-contained repaired Python code inside "
        "a single ```python ... ``` code block."
    )
    return [
        {"role": "system", "content": REPAIR_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 06 (B2): Execution-Guided CI Repair for failed C0 tasks."
    )
    parser.add_argument(
        "--c0-model",
        type=str,
        default="deepseek",
        help="Source C0 model alias (reads raw_c0_{c0_model}.jsonl & eval_{c0_model}.jsonl; default: deepseek).",
    )
    parser.add_argument(
        "--repair-model",
        type=str,
        required=True,
        help="Repair model alias used for .env lookup (e.g., qwen, deepseek).",
    )
    parser.add_argument(
        "--exp-tag",
        type=str,
        default=None,
        help="Experiment tag for output `data/repair_{exp_tag}.jsonl` (default: b2_{repair_model}).",
    )
    parser.add_argument(
        "--model-name",
        type=str,
        default=None,
        help="Optional override for the repair API model name.",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default=None,
        help="Optional override for the OpenAI-compatible base URL.",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="Optional override for the API key.",
    )
    parser.add_argument(
        "--c0-input",
        type=Path,
        default=None,
        help="Optional custom C0 JSONL path (default: data/raw_c0_{c0_model}.jsonl).",
    )
    parser.add_argument(
        "--eval-input",
        type=Path,
        default=None,
        help="Optional custom C0 evaluation JSONL path (default: data/eval_{c0_model}.jsonl).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output repair JSONL path (default: data/repair_{exp_tag}.jsonl).",
    )
    parser.add_argument(
        "--only-failed-eval",
        type=Path,
        nargs="*",
        default=None,
        help="Optional extra eval_*.jsonl files; if set, only repair tasks that also failed (repair_pass==0) in all given files (for optional Tier-3 escalation).",
    )
    parser.add_argument(
        "--task-ids",
        type=str,
        nargs="*",
        default=None,
        help="Optional explicit subset of task_ids to repair (e.g., for stratified probes).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only repair the first N failed tasks (for smoke testing, e.g., --limit 5).",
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
        help="Maximum completion tokens per repair call (default: 4096).",
    )
    parser.add_argument(
        "--thinking",
        type=str,
        choices=["auto", "disabled", "low", "medium", "high", "max"],
        default=None,
        help="Control native thinking mode for reasoning models (e.g., disabled, low).",
    )
    parser.add_argument(
        "--max-trace-chars",
        type=int,
        default=1000,
        help="Maximum character length of cleaned traceback included in prompt (default: 1000).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Per-request HTTP timeout in seconds (default: 120.0).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=6,
        help="Number of concurrent API worker threads (default: 6).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    c0_alias = sanitize_model_tag(args.c0_model)
    thinking_arg = None if args.thinking in {None, "auto"} else args.thinking
    config = load_model_config(
        model_alias=args.repair_model,
        api_key=args.api_key,
        base_url=args.base_url,
        model_name=args.model_name,
        thinking=thinking_arg,
    )

    exp_tag = sanitize_model_tag(args.exp_tag or f"b2_{config.alias}")
    c0_path = args.c0_input or (DATA_DIR / f"raw_c0_{c0_alias}.jsonl")
    eval_path = args.eval_input or (DATA_DIR / f"eval_{c0_alias}.jsonl")
    output_path = args.output or (DATA_DIR / f"repair_{exp_tag}.jsonl")

    if not c0_path.exists():
        raise FileNotFoundError(f"C0 input file not found: {c0_path}")
    if not eval_path.exists():
        raise FileNotFoundError(f"Eval input file not found: {eval_path}")

    # Load C0 records and C0 evaluation records
    c0_by_id: dict[str, dict[str, Any]] = {}
    for rec in load_jsonl(c0_path):
        tid = rec.get("task_id")
        if tid and (rec.get("extracted_code") or "").strip():
            c0_by_id[str(tid)] = rec

    eval_by_id: dict[str, dict[str, Any]] = {}
    for rec in load_jsonl(eval_path):
        tid = rec.get("task_id")
        if tid and "r0_pass" in rec:
            eval_by_id[str(tid)] = rec

    # Optional filter for Tier-3 fallback (tasks still failing in earlier repair evals)
    allowed_residual_ids: set[str] | None = None
    if args.only_failed_eval:
        for extra_eval_path in args.only_failed_eval:
            if not extra_eval_path.exists():
                raise FileNotFoundError(f"Extra eval file not found: {extra_eval_path}")
            failed_here = {
                str(r["task_id"])
                for r in load_jsonl(extra_eval_path)
                if r.get("task_id") and int(r.get("repair_pass", r.get("r1_pass", 0))) == 0
            }
            if allowed_residual_ids is None:
                allowed_residual_ids = failed_here
            else:
                allowed_residual_ids &= failed_here

    tasks = load_bigcodebench_hard()
    task_map = {t["task_id"]: t for t in tasks}

    # Filter strictly to r0_pass == 0 tasks in canonical BigCodeBench-Hard order
    failed_task_ids = [
        t["task_id"]
        for t in tasks
        if t["task_id"] in c0_by_id
        and t["task_id"] in eval_by_id
        and int(eval_by_id[t["task_id"]]["r0_pass"]) == 0
    ]
    if allowed_residual_ids is not None:
        failed_task_ids = [tid for tid in failed_task_ids if tid in allowed_residual_ids]
    if args.task_ids:
        explicit_set = set(args.task_ids)
        failed_task_ids = [tid for tid in failed_task_ids if tid in explicit_set]

    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("--limit must be a positive integer.")
        failed_task_ids = failed_task_ids[: args.limit]

    completed_ids = load_completed_task_ids(output_path)
    pending_ids = [tid for tid in failed_task_ids if tid not in completed_ids]

    print(
        f"[06_repair_ci] Exp tag: {exp_tag} | C0 source: {c0_alias} -> Repair model: {config.alias} ({config.model_name})"
        + (f" | thinking: {config.thinking}" if config.thinking else "")
        + f" | max_tokens: {args.max_tokens} | workers: {max(1, args.workers)}\n"
        f"[06_repair_ci] Targeted failed tasks (r0_pass==0): {len(failed_task_ids)} "
        f"| Already repaired: {len(failed_task_ids) - len(pending_ids)} | Pending: {len(pending_ids)}\n"
        f"[06_repair_ci] Output: {output_path}"
    )

    if not pending_ids:
        print("[06_repair_ci] All targeted failed tasks are already repaired. Nothing to do.")
        return

    write_lock = threading.Lock()
    repaired_count = 0
    changed_count = 0
    failed_count = 0
    non_stop_count = 0
    empty_code_count = 0
    total_tokens_sum = 0
    prompt_tokens_sum = 0
    completion_tokens_sum = 0
    reasoning_tokens_sum = 0
    total_latency_sum = 0.0

    def _repair_one(task_id: str) -> dict[str, Any]:
        task = task_map[task_id]
        c0_rec = c0_by_id[task_id]
        ev_rec = eval_by_id[task_id]

        entry_point = task.get("entry_point", "task_func")
        c0_code = c0_rec["extracted_code"]
        r0_status = str(ev_rec.get("r0_status", "fail"))
        r0_error = str(ev_rec.get("r0_error", ""))

        error_sig = parse_error_signature(
            r0_status=r0_status,
            r0_error=r0_error,
            max_trace_chars=args.max_trace_chars,
        )
        messages = build_repair_messages(
            instruct_prompt=task["instruct_prompt"],
            c0_code=c0_code,
            r0_status=r0_status,
            error_sig=error_sig,
        )

        client = create_openai_client(config, timeout=args.timeout)
        result = call_chat_completion(
            client=client,
            model_name=config.model_name,
            messages=messages,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            thinking=config.thinking,
        )
        extracted_code = extract_python_code(
            result.raw_response,
            entry_point=entry_point,
        )
        code_changed = extracted_code.strip() != c0_code.strip()

        return {
            "task_id": task_id,
            "exp_tag": exp_tag,
            "c0_model_alias": c0_alias,
            "c0_model_name": c0_rec.get("model_name", c0_alias),
            "repair_model_alias": config.alias,
            "repair_model_name": config.model_name,
            "repair_thinking": config.thinking or "auto",
            "entry_point": entry_point,
            "temperature": args.temperature,
            "r0_status": r0_status,
            "error_category": error_sig["error_category"],
            "exception_type": error_sig["exception_type"],
            "failed_test_name": error_sig["failed_test_name"],
            "cleaned_traceback": error_sig["cleaned_traceback"],
            "raw_response": result.raw_response,
            "reasoning_content": result.reasoning_content,
            "extracted_code": extracted_code,
            "code_changed": code_changed,
            "prompt_tokens": result.prompt_tokens,
            "completion_tokens": result.completion_tokens,
            "reasoning_tokens": result.reasoning_tokens,
            "total_tokens": result.total_tokens,
            "latency_sec": result.latency_sec,
            "finish_reason": result.finish_reason,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    def _record_result(record: dict[str, Any]) -> None:
        nonlocal repaired_count, changed_count, non_stop_count, empty_code_count
        nonlocal total_tokens_sum, prompt_tokens_sum, completion_tokens_sum
        nonlocal reasoning_tokens_sum, total_latency_sum

        if not record["extracted_code"]:
            empty_code_count += 1
            tqdm.write(
                f"[Warning] Task {record['task_id']} produced empty extracted_code "
                f"(finish_reason={record['finish_reason']}, completion_tokens={record['completion_tokens']})."
            )
        if record["finish_reason"] != "stop":
            non_stop_count += 1
            tqdm.write(
                f"[Warning] Task {record['task_id']} finished with finish_reason={record['finish_reason']} "
                f"(completion_tokens={record['completion_tokens']}, reasoning_tokens={record['reasoning_tokens']})."
            )

        with write_lock:
            append_jsonl_record(output_path, record)

        repaired_count += 1
        if record["code_changed"]:
            changed_count += 1
        total_tokens_sum += record["total_tokens"]
        prompt_tokens_sum += record["prompt_tokens"]
        completion_tokens_sum += record["completion_tokens"]
        reasoning_tokens_sum += record["reasoning_tokens"]
        total_latency_sum += record["latency_sec"]

    num_workers = max(1, args.workers)
    if num_workers == 1:
        for tid in tqdm(pending_ids, desc=f"CI Repair ({exp_tag})", unit="task"):
            try:
                rec = _repair_one(tid)
                _record_result(rec)
            except Exception as exc:
                failed_count += 1
                tqdm.write(f"[Error] Repair for {tid} failed: {exc}")
    else:
        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = {executor.submit(_repair_one, tid): tid for tid in pending_ids}
            for fut in tqdm(
                as_completed(futures),
                total=len(futures),
                desc=f"CI Repair ({exp_tag})",
                unit="task",
            ):
                tid = futures[fut]
                try:
                    rec = fut.result()
                    _record_result(rec)
                except Exception as exc:
                    failed_count += 1
                    tqdm.write(f"[Error] Repair for {tid} failed: {exc}")

    avg_tokens = (total_tokens_sum / repaired_count) if repaired_count else 0.0
    avg_prompt = (prompt_tokens_sum / repaired_count) if repaired_count else 0.0
    avg_comp = (completion_tokens_sum / repaired_count) if repaired_count else 0.0
    avg_reasoning = (reasoning_tokens_sum / repaired_count) if repaired_count else 0.0
    avg_latency = (total_latency_sum / repaired_count) if repaired_count else 0.0
    print(
        f"\n[06_repair_ci] Done! Newly repaired: {repaired_count} (code changed: {changed_count}) "
        f"| Failed: {failed_count} | Non-stop: {non_stop_count} | Empty code: {empty_code_count}\n"
        f"[06_repair_ci] Session tokens: {total_tokens_sum} (avg {avg_tokens:.1f}/task: "
        f"in={avg_prompt:.1f}, out={avg_comp:.1f}, reas={avg_reasoning:.1f}) | Avg latency: {avg_latency:.2f}s\n"
        f"[06_repair_ci] Saved to: {output_path}"
    )


if __name__ == "__main__":
    main()
