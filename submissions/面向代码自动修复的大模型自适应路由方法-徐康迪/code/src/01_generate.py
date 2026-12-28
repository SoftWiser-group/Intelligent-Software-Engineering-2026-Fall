"""Stage 01: Generate initial code C0 on BigCodeBench-Hard (Instruct) and record T0.

Outputs one JSONL record per task to `data/raw_c0_{model}.jsonl` with checkpoint/resume
support by `task_id` and `--limit N` for smoke testing.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from tqdm import tqdm

# Allow running directly via `python src/01_generate.py` or `python -m src.01_generate`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import (
    DATA_DIR,
    append_jsonl_record,
    call_chat_completion,
    create_openai_client,
    extract_python_code,
    load_bigcodebench_hard,
    load_completed_task_ids,
    load_model_config,
)

SYSTEM_PROMPT = (
    "You are an expert Python software engineer. "
    "Solve the user's programming task carefully and accurately. "
    "Output a complete, self-contained Python solution wrapped inside a single "
    "```python ... ``` code block, including all required imports and the exact "
    "function signature requested."
)


def build_generation_messages(instruct_prompt: str) -> list[dict[str, str]]:
    """Construct chat messages for BigCodeBench-Hard Instruct C0 generation."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": instruct_prompt.strip()},
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 01: Generate initial code C0 on BigCodeBench-Hard (Instruct)."
    )
    parser.add_argument(
        "--model",
        type=str,
        default="deepseek",
        help="Model alias used for .env lookup and output filename (e.g., deepseek, qwen).",
    )
    parser.add_argument(
        "--model-name",
        type=str,
        default=None,
        help="Optional override for the API model name (overrides <MODEL>_MODEL in .env).",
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
        "--limit",
        type=int,
        default=None,
        help="Only run the first N tasks (for smoke testing, e.g., --limit 3).",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature (default: 0.0 for deterministic Pass@1).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=4096,
        help="Maximum completion tokens per generation call (default: 4096).",
    )
    parser.add_argument(
        "--thinking",
        type=str,
        choices=["auto", "disabled", "low", "high", "max"],
        default=None,
        help="Control native thinking mode for reasoning models (e.g., disabled, low, high).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Per-request HTTP timeout in seconds (default: 120.0).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Custom output JSONL path (default: data/raw_c0_{model}.jsonl).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    thinking_arg = None if args.thinking in {None, "auto"} else args.thinking
    config = load_model_config(
        model_alias=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
        model_name=args.model_name,
        thinking=thinking_arg,
    )
    output_path = args.output or (DATA_DIR / f"raw_c0_{config.alias}.jsonl")

    tasks = load_bigcodebench_hard()
    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("--limit must be a positive integer.")
        tasks = tasks[: args.limit]

    completed_ids = load_completed_task_ids(output_path)
    pending_tasks = [t for t in tasks if t["task_id"] not in completed_ids]

    print(
        f"[01_generate] Model alias: {config.alias} | API model: {config.model_name}"
        + (f" | thinking: {config.thinking}" if config.thinking else "")
        + f"\n[01_generate] Base URL: {config.base_url}\n"
        f"[01_generate] Target tasks: {len(tasks)} | Already completed: {len(tasks) - len(pending_tasks)} "
        f"| Pending: {len(pending_tasks)}\n"
        f"[01_generate] Output file: {output_path}"
    )

    if not pending_tasks:
        print("[01_generate] All target tasks are already completed. Nothing to do.")
        return

    client = create_openai_client(config, timeout=args.timeout)

    generated_count = 0
    failed_count = 0
    total_tokens_sum = 0
    total_latency_sum = 0.0

    for task in tqdm(pending_tasks, desc=f"Generating C0 ({config.alias})", unit="task"):
        task_id = task["task_id"]
        entry_point = task.get("entry_point", "task_func")
        instruct_prompt = task["instruct_prompt"]
        messages = build_generation_messages(instruct_prompt)

        try:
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
            if not extracted_code:
                tqdm.write(
                    f"[Warning] Task {task_id} produced empty extracted_code "
                    f"(finish_reason={result.finish_reason}, completion_tokens={result.completion_tokens}). "
                    "Consider increasing --max-tokens."
                )
            record = {
                "task_id": task_id,
                "model_alias": config.alias,
                "model_name": config.model_name,
                "entry_point": entry_point,
                "temperature": args.temperature,
                "raw_response": result.raw_response,
                "reasoning_content": result.reasoning_content,
                "extracted_code": extracted_code,
                "prompt_tokens": result.prompt_tokens,
                "completion_tokens": result.completion_tokens,
                "total_tokens": result.total_tokens,
                "latency_sec": result.latency_sec,
                "finish_reason": result.finish_reason,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            append_jsonl_record(output_path, record)

            generated_count += 1
            total_tokens_sum += result.total_tokens
            total_latency_sum += result.latency_sec

        except Exception as exc:
            failed_count += 1
            tqdm.write(f"[Error] Task {task_id} failed: {exc}")

    avg_latency = (total_latency_sum / generated_count) if generated_count else 0.0
    print(
        f"\n[01_generate] Done! Newly generated: {generated_count} | Failed: {failed_count}\n"
        f"[01_generate] Session tokens (T0): {total_tokens_sum} | Avg latency: {avg_latency:.2f}s\n"
        f"[01_generate] Saved to: {output_path}"
    )


if __name__ == "__main__":
    main()
