"""Shared utilities for API calls, code extraction, dataset loading, and JSONL I/O."""

from __future__ import annotations

import json
import os
import random
import re
import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
LOCAL_BCB_HARD_PATH = DATA_DIR / "bigcodebench_hard.jsonl"

# Load .env from project root once at import time (override=False preserves shell env)
load_dotenv(PROJECT_ROOT / ".env", override=False)

# Model alias -> environment variable prefix mapping
MODEL_ENV_PREFIX: dict[str, str] = {
    "deepseek": "DEEPSEEK",
    "qwen": "QWEN",
}

_PLACEHOLDER_MARKERS = (
    "your_api_key_here",
    "your_deepseek_api_key_here",
    "your_qwen_api_key_here",
)


@dataclass
class ModelConfig:
    """Resolved OpenAI-compatible model endpoint configuration."""

    alias: str
    model_name: str
    api_key: str
    base_url: str
    thinking: str | None = None


@dataclass
class LLMCallResult:
    """Structured output of a single chat completion call."""

    raw_response: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_sec: float
    finish_reason: str | None = None
    reasoning_content: str = ""
    reasoning_tokens: int = 0


def sanitize_model_tag(tag: str) -> str:
    """Sanitize model alias/tag for safe cross-platform filenames."""
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", tag.strip().lower()).strip("_")
    return cleaned or "model"


def load_model_config(
    model_alias: str,
    api_key: str | None = None,
    base_url: str | None = None,
    model_name: str | None = None,
    thinking: str | None = None,
) -> ModelConfig:
    """Resolve API credentials and model ID for a given model alias.

    Priority: explicit CLI argument > model-specific env var > generic env var.
    """
    load_dotenv(PROJECT_ROOT / ".env", override=False)

    alias_key = model_alias.strip().lower()
    prefix = MODEL_ENV_PREFIX.get(alias_key, re.sub(r"[^A-Z0-9]+", "_", alias_key.upper()))

    resolved_key = (
        api_key
        or os.getenv(f"{prefix}_API_KEY")
        or os.getenv("API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or ""
    ).strip()

    resolved_base_url = (
        base_url
        or os.getenv(f"{prefix}_BASE_URL")
        or os.getenv("BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
        or ""
    ).strip()

    resolved_model_name = (
        model_name
        or os.getenv(f"{prefix}_MODEL")
        or os.getenv("MODEL_NAME")
        or model_alias
    ).strip()

    if not resolved_key or resolved_key.lower() in _PLACEHOLDER_MARKERS:
        raise ValueError(
            f"Missing valid API key for model alias '{model_alias}'. "
            f"Please copy '.env.example' to '.env' and set {prefix}_API_KEY (or API_KEY)."
        )

    if not resolved_base_url:
        raise ValueError(
            f"Missing BASE_URL for model alias '{model_alias}'. "
            f"Please set {prefix}_BASE_URL (or BASE_URL) in '.env'."
        )

    resolved_thinking = (
        thinking
        or os.getenv(f"{prefix}_THINKING")
        or os.getenv("THINKING")
        or ""
    ).strip().lower() or None

    return ModelConfig(
        alias=sanitize_model_tag(model_alias),
        model_name=resolved_model_name,
        api_key=resolved_key,
        base_url=resolved_base_url,
        thinking=resolved_thinking,
    )


def create_openai_client(config: ModelConfig, timeout: float = 120.0) -> OpenAI:
    """Create an OpenAI-compatible client for the given ModelConfig."""
    return OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
        timeout=timeout,
    )


def call_chat_completion(
    client: OpenAI,
    model_name: str,
    messages: list[dict[str, str]],
    temperature: float = 0.0,
    max_tokens: int = 2048,
    thinking: str | None = None,
    max_retries: int = 5,
    base_backoff_sec: float = 2.0,
    max_backoff_sec: float = 60.0,
) -> LLMCallResult:
    """Invoke an OpenAI-compatible chat completion API with exponential-backoff retry."""
    last_error: Exception | None = None

    request_kwargs: dict[str, Any] = {
        "model": model_name,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if thinking == "disabled":
        request_kwargs["extra_body"] = {"thinking": {"type": "disabled"}}
    elif thinking in {"low", "medium", "high", "max"}:
        request_kwargs["extra_body"] = {"thinking": {"type": "enabled"}}
        request_kwargs["reasoning_effort"] = thinking

    for attempt in range(1, max_retries + 1):
        start_time = time.perf_counter()
        try:
            response = client.chat.completions.create(**request_kwargs)
            latency = round(time.perf_counter() - start_time, 4)

            choice = response.choices[0]
            content = choice.message.content or ""
            reasoning_content = getattr(choice.message, "reasoning_content", None) or ""
            finish_reason = getattr(choice, "finish_reason", None)

            usage = getattr(response, "usage", None)
            prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
            completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
            total_tokens = int(
                getattr(usage, "total_tokens", 0) or (prompt_tokens + completion_tokens)
            )
            comp_details = getattr(usage, "completion_tokens_details", None)
            reasoning_tokens = int(
                getattr(comp_details, "reasoning_tokens", 0)
                or getattr(usage, "reasoning_tokens", 0)
                or 0
            )

            return LLMCallResult(
                raw_response=content,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                latency_sec=latency,
                finish_reason=finish_reason,
                reasoning_content=reasoning_content,
                reasoning_tokens=reasoning_tokens,
            )

        except (
            RateLimitError,
            APITimeoutError,
            APIConnectionError,
            InternalServerError,
        ) as exc:
            last_error = exc
        except APIStatusError as exc:
            # Retry on transient HTTP errors (408, 409, 429, 5xx); fail fast on 4xx auth/bad-request
            if exc.status_code not in {408, 409, 429} and exc.status_code < 500:
                raise
            last_error = exc

        if attempt < max_retries:
            sleep_sec = min(base_backoff_sec * (2 ** (attempt - 1)), max_backoff_sec)
            sleep_sec += random.uniform(0.0, 0.5 * base_backoff_sec)
            print(
                f"[Retry {attempt}/{max_retries - 1}] Transient API error ({type(last_error).__name__}): "
                f"{last_error}. Waiting {sleep_sec:.1f}s..."
            )
            time.sleep(sleep_sec)

    raise RuntimeError(
        f"Chat completion failed after {max_retries} attempts for model '{model_name}': {last_error}"
    ) from last_error


# Regex patterns for extracting fenced code blocks from LLM responses
_PY_FENCE_RE = re.compile(
    r"```(?:python|py)\s*\r?\n(.*?)```",
    re.DOTALL | re.IGNORECASE,
)
_ANY_FENCE_RE = re.compile(
    r"```[a-zA-Z0-9_-]*\s*\r?\n(.*?)```",
    re.DOTALL,
)
_UNCLOSED_PY_FENCE_RE = re.compile(
    r"```(?:python|py)?\s*\r?\n(.*)$",
    re.DOTALL | re.IGNORECASE,
)


def extract_python_code(
    raw_response: str,
    entry_point: str | None = None,
) -> str:
    """Extract Python code cleanly from an LLM response.

    Extraction priority:
      1. Fenced ```python / ```py blocks.
      2. Generic fenced ``` blocks.
      3. Unclosed fenced block (e.g., if truncated by max_tokens).
      4. Raw response fallback (trimming leading prose before first import/def/class).

    When multiple fenced blocks exist and `entry_point` is provided, prefer the last
    block that defines `def <entry_point>(` (handles models that show a snippet first
    and the full self-contained solution last). Otherwise pick the longest block.
    """
    if not raw_response:
        return ""

    text = raw_response.strip()

    # 1 & 2. Collect fenced blocks
    blocks = [m.group(1).strip() for m in _PY_FENCE_RE.finditer(text) if m.group(1).strip()]
    if not blocks:
        blocks = [m.group(1).strip() for m in _ANY_FENCE_RE.finditer(text) if m.group(1).strip()]

    if blocks:
        if entry_point:
            entry_pattern = re.compile(rf"^\s*def\s+{re.escape(entry_point)}\s*\(", re.MULTILINE)
            matching = [b for b in blocks if entry_pattern.search(b)]
            if matching:
                return matching[-1]
        return max(blocks, key=len)

    # 3. Unclosed code fence (e.g., truncated completion)
    unclosed = _UNCLOSED_PY_FENCE_RE.search(text)
    if unclosed and unclosed.group(1).strip():
        return unclosed.group(1).strip()

    # 4. Fallback: strip leading non-code prose before first Python statement
    lines = text.splitlines()
    code_start_re = re.compile(r"^\s*(?:import\s+|from\s+\S+\s+import\s+|def\s+|class\s+|@)")
    for idx, line in enumerate(lines):
        if code_start_re.match(line):
            return "\n".join(lines[idx:]).strip()

    return text


def load_jsonl(path: Path | str) -> list[dict[str, Any]]:
    """Read all JSON objects from a JSONL file. Returns an empty list if missing."""
    file_path = Path(path)
    if not file_path.exists():
        return []

    records: list[dict[str, Any]] = []
    with file_path.open("r", encoding="utf-8") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                print(f"[Warning] Skipping malformed JSON at {file_path}:{line_no} ({exc})")
    return records


def load_completed_task_ids(path: Path | str) -> set[str]:
    """Return the set of task_ids already persisted with non-empty output."""
    completed: set[str] = set()
    for record in load_jsonl(path):
        task_id = record.get("task_id")
        has_output = bool((record.get("extracted_code") or "").strip())
        if task_id and not record.get("error") and has_output:
            completed.add(str(task_id))
    return completed


def append_jsonl_record(path: Path | str, record: dict[str, Any]) -> None:
    """Append a single JSON record to a JSONL file and flush immediately to disk."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def write_jsonl(path: Path | str, records: Iterable[dict[str, Any]]) -> None:
    """Write an iterable of dicts to a JSONL file (overwriting any existing file)."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_bigcodebench_hard(
    local_snapshot: Path | str = LOCAL_BCB_HARD_PATH,
    refresh: bool = False,
) -> list[dict[str, Any]]:
    """Load the 148 BigCodeBench-Hard tasks as an ordered list of dicts.

    Uses the local workspace snapshot (`data/bigcodebench_hard.jsonl`) when present
    so downstream stages run instantaneously offline. Falls back to
    `bigcodebench.data.get_bigcodebench(subset="hard")` and caches the snapshot.
    """
    snapshot_path = Path(local_snapshot)
    if snapshot_path.exists() and not refresh:
        tasks = load_jsonl(snapshot_path)
        if len(tasks) > 0:
            return tasks

    # Avoid Windows/proxy stalls in huggingface_hub's xet backend
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    from bigcodebench.data import get_bigcodebench

    dataset_map = get_bigcodebench(subset="hard")
    tasks = list(dataset_map.values())
    write_jsonl(snapshot_path, tasks)
    return tasks
