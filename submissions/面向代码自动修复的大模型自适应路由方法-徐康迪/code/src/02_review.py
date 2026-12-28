"""Stage 02: Static Code Review (no test feedback) on initial code C0 -> revised C1.

Supports both Phase 1 same-model self-review (`--model deepseek`) and Phase 2
escalation review (`--c0-model qwen --reviewer-model deepseek --exp-tag qwen_by_deepseek`
or `--c0-model deepseek --reviewer-model deepseek --thinking low --exp-tag deepseek_thinklow`).

Reads `data/raw_c0_{c0_model}.jsonl`, feeds the task specification together with C0
into the reviewer model to audit logic bugs, edge cases, and third-party library API
misuse, and writes revised code C1 plus extra token cost T1 to `data/raw_c1_{exp_tag}.jsonl`.
Supports checkpoint/resume by `task_id`, `--limit N` for smoke testing, and optional
multi-threaded `--workers` execution.
"""

from __future__ import annotations

import argparse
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

REVIEW_SYSTEM_PROMPT = (
    "You are a senior Python code reviewer conducting a careful static code review "
    "without running tests. Inspect the candidate implementation against the task "
    "specification for:\n"
    "1. Logic bugs, subtle specification mismatches, or wrong return formats/types;\n"
    "2. Missing edge cases, boundary conditions, or incorrect exception types/messages;\n"
    "3. Third-party library API misuse (invalid arguments, deprecated calls, missing imports).\n\n"
    "If you find any bugs or risks, fix them carefully. If the implementation is already "
    "completely correct, preserve it without unnecessary rewrites. "
    "Finally, output the complete, self-contained revised Python code inside a single "
    "```python ... ``` code block, including all required imports and the exact function signature."
)


def build_review_messages(instruct_prompt: str, c0_code: str) -> list[dict[str, str]]:
    """Construct static Self-Review chat messages from task spec and initial code C0."""
    user_content = (
        "### Task Specification\n"
        f"{instruct_prompt.strip()}\n\n"
        "### Candidate Implementation (C0)\n"
        "```python\n"
        f"{c0_code.strip()}\n"
        "```\n\n"
        "Please review the candidate implementation carefully against every requirement above, "
        "fix any logic bugs, edge-case issues, or library API misuses, and return the final "
        "complete self-contained Python code in a single ```python ... ``` code block."
    )
    return [
        {"role": "system", "content": REVIEW_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 02: Perform static review (self-review or escalation) on C0 -> C1."
    )
    parser.add_argument(
        "--model",
        type=str,
        default="deepseek",
        help="Default model alias for both C0 input and reviewer (backward-compatible with Phase 1).",
    )
    parser.add_argument(
        "--c0-model",
        type=str,
        default=None,
        help="Source C0 model alias for `data/raw_c0_{c0_model}.jsonl` (default: inferred from --input or --model).",
    )
    parser.add_argument(
        "--reviewer-model",
        type=str,
        default=None,
        help="Reviewer model alias used for .env lookup (default: --model).",
    )
    parser.add_argument(
        "--exp-tag",
        type=str,
        default=None,
        help="Experiment tag for output filename `data/raw_c1_{exp_tag}.jsonl` (default: reviewer alias, or `{c0}_by_{reviewer}` if different).",
    )
    parser.add_argument(
        "--model-name",
        type=str,
        default=None,
        help="Optional override for the reviewer API model name.",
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
        "--input",
        type=Path,
        default=None,
        help="Input C0 JSONL path (default: data/raw_c0_{c0_model}.jsonl).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output C1 JSONL path (default: data/raw_c1_{exp_tag}.jsonl).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only review the first N tasks from C0 (for smoke testing, e.g., --limit 3).",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature (default: 0.0 for deterministic review).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=4096,
        help="Maximum completion tokens per review call (default: 4096).",
    )
    parser.add_argument(
        "--thinking",
        type=str,
        choices=["auto", "disabled", "low", "medium", "high", "max"],
        default=None,
        help="Control native thinking mode for reasoning models (e.g., disabled, low, medium, high).",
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
        default=1,
        help="Number of concurrent API worker threads (default: 1).",
    )
    return parser.parse_args()


def _infer_c0_alias(args: argparse.Namespace, reviewer_alias: str) -> str:
    if args.c0_model:
        return sanitize_model_tag(args.c0_model)
    if args.input is not None:
        stem = args.input.stem
        if stem.startswith("raw_c0_"):
            return sanitize_model_tag(stem.removeprefix("raw_c0_"))
    return sanitize_model_tag(args.model or reviewer_alias)


def main() -> None:
    args = parse_args()

    reviewer_alias_arg = args.reviewer_model or args.model
    thinking_arg = None if args.thinking in {None, "auto"} else args.thinking
    config = load_model_config(
        model_alias=reviewer_alias_arg,
        api_key=args.api_key,
        base_url=args.base_url,
        model_name=args.model_name,
        thinking=thinking_arg,
    )
    c0_alias = _infer_c0_alias(args, config.alias)

    if args.exp_tag:
        exp_tag = sanitize_model_tag(args.exp_tag)
    elif c0_alias != config.alias:
        exp_tag = sanitize_model_tag(f"{c0_alias}_by_{config.alias}")
    else:
        exp_tag = config.alias

    input_path = args.input or (DATA_DIR / f"raw_c0_{c0_alias}.jsonl")
    output_path = args.output or (DATA_DIR / f"raw_c1_{exp_tag}.jsonl")

    if not input_path.exists():
        raise FileNotFoundError(
            f"C0 input file not found: {input_path}. Run src/01_generate.py first."
        )

    c0_records = load_jsonl(input_path)
    # Deduplicate by task_id keeping the latest valid record with non-empty code
    c0_by_id: dict[str, dict[str, Any]] = {}
    for rec in c0_records:
        tid = rec.get("task_id")
        if tid and (rec.get("extracted_code") or "").strip():
            c0_by_id[tid] = rec

    tasks = load_bigcodebench_hard()
    task_map = {t["task_id"]: t for t in tasks}

    # Preserve benchmark order for all tasks present in C0
    ordered_c0 = [c0_by_id[t["task_id"]] for t in tasks if t["task_id"] in c0_by_id]
    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("--limit must be a positive integer.")
        ordered_c0 = ordered_c0[: args.limit]

    completed_ids = load_completed_task_ids(output_path)
    pending = [rec for rec in ordered_c0 if rec["task_id"] not in completed_ids]

    print(
        f"[02_review] Exp tag: {exp_tag} | C0 model: {c0_alias} -> Reviewer: {config.alias} ({config.model_name})"
        + (f" | thinking: {config.thinking}" if config.thinking else "")
        + f" | max_tokens: {args.max_tokens} | workers: {max(1, args.workers)}"
        + f"\n[02_review] Input C0: {input_path} ({len(ordered_c0)} targeted)\n"
        f"[02_review] Already reviewed: {len(ordered_c0) - len(pending)} | Pending: {len(pending)}\n"
        f"[02_review] Output C1: {output_path}"
    )

    if not pending:
        print("[02_review] All target tasks are already reviewed. Nothing to do.")
        return

    write_lock = threading.Lock()
    reviewed_count = 0
    changed_count = 0
    failed_count = 0
    non_stop_count = 0
    empty_code_count = 0
    total_tokens_sum = 0
    reasoning_tokens_sum = 0
    total_latency_sum = 0.0

    def _review_one(c0_rec: dict[str, Any]) -> dict[str, Any]:
        task_id = c0_rec["task_id"]
        task = task_map[task_id]
        entry_point = task.get("entry_point", "task_func")
        c0_code = c0_rec["extracted_code"]
        messages = build_review_messages(task["instruct_prompt"], c0_code)

        # Create per-call or thread-safe client (OpenAI client uses httpx pool)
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
            "model_alias": exp_tag,
            "model_name": config.model_name,
            "c0_model_alias": c0_alias,
            "c0_model_name": c0_rec.get("model_name", c0_alias),
            "reviewer_model_alias": config.alias,
            "reviewer_model_name": config.model_name,
            "reviewer_thinking": config.thinking or "auto",
            "entry_point": entry_point,
            "temperature": args.temperature,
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
        nonlocal reviewed_count, changed_count, non_stop_count, empty_code_count
        nonlocal total_tokens_sum, reasoning_tokens_sum, total_latency_sum
        if not record["extracted_code"]:
            empty_code_count += 1
            tqdm.write(
                f"[Warning] Task {record['task_id']} produced empty extracted_code "
                f"(finish_reason={record['finish_reason']}, "
                f"completion_tokens={record['completion_tokens']})."
            )
        if record["finish_reason"] != "stop":
            non_stop_count += 1
            tqdm.write(
                f"[Warning] Task {record['task_id']} finished with finish_reason={record['finish_reason']} "
                f"(completion_tokens={record['completion_tokens']}, reasoning_tokens={record['reasoning_tokens']})."
            )
        with write_lock:
            append_jsonl_record(output_path, record)
        reviewed_count += 1
        if record["code_changed"]:
            changed_count += 1
        total_tokens_sum += record["total_tokens"]
        reasoning_tokens_sum += record["reasoning_tokens"]
        total_latency_sum += record["latency_sec"]

    num_workers = max(1, args.workers)
    if num_workers == 1:
        for c0_rec in tqdm(pending, desc=f"Review C1 ({exp_tag})", unit="task"):
            try:
                rec = _review_one(c0_rec)
                _record_result(rec)
            except Exception as exc:
                failed_count += 1
                tqdm.write(f"[Error] Review for {c0_rec['task_id']} failed: {exc}")
    else:
        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = {executor.submit(_review_one, rec): rec["task_id"] for rec in pending}
            for fut in tqdm(as_completed(futures), total=len(futures), desc=f"Review C1 ({exp_tag})", unit="task"):
                tid = futures[fut]
                try:
                    rec = fut.result()
                    _record_result(rec)
                except Exception as exc:
                    failed_count += 1
                    tqdm.write(f"[Error] Review for {tid} failed: {exc}")

    avg_latency = (total_latency_sum / reviewed_count) if reviewed_count else 0.0
    avg_tokens = (total_tokens_sum / reviewed_count) if reviewed_count else 0.0
    avg_reasoning = (reasoning_tokens_sum / reviewed_count) if reviewed_count else 0.0
    print(
        f"\n[02_review] Done! Newly reviewed: {reviewed_count} (code changed: {changed_count}) "
        f"| Failed: {failed_count} | Non-stop: {non_stop_count} | Empty code: {empty_code_count}\n"
        f"[02_review] Session tokens (T1): {total_tokens_sum} (avg {avg_tokens:.1f}/task, "
        f"avg reasoning {avg_reasoning:.1f}/task) | Avg latency: {avg_latency:.2f}s\n"
        f"[02_review] Saved to: {output_path}"
    )


if __name__ == "__main__":
    main()
