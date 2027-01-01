"""Selectively compact closed failure ranges for mini-SWE-agent Chat Completions."""

import json
import re
from collections import Counter
from dataclasses import dataclass

from experience import is_env_signature


TOKENIZER = "context-json-lexical-v1 (estimate)"
_TOKEN = re.compile(r"[A-Za-z0-9_]{1,4}|[ \t]{1,4}|.", re.DOTALL)


@dataclass(frozen=True)
class EvictionConfig:
    context_token_budget: int = 12_000
    context_keep_recent_turns: int = 2

    def __post_init__(self) -> None:
        if self.context_token_budget < 0 or self.context_keep_recent_turns < 1:
            raise ValueError("Expected a nonnegative budget and at least one protected assistant turn")


@dataclass
class QueryContext:
    messages: list[dict]
    message_map: list[int | dict]
    events: list[dict]
    metrics: dict


def _measure(message: dict) -> tuple[int, int]:
    payload = json.dumps({key: value for key, value in message.items() if key != "extra"},
                         ensure_ascii=False, separators=(",", ":"))
    return len(_TOKEN.findall(payload)), len(payload.encode("utf-8"))


def _call_ids(message: dict) -> list[str]:
    return [
        call["id"] for call in message.get("tool_calls") or []
        if isinstance(call, dict) and isinstance(call.get("id"), str) and call["id"]
    ]


def _complete_turns(messages: list[dict]) -> dict[int, int]:
    calls = Counter(call_id for message in messages for call_id in _call_ids(message))
    results = Counter(message.get("tool_call_id") for message in messages if message.get("role") == "tool")
    turns = {}
    for index, message in enumerate(messages):
        if message.get("role") != "assistant":
            continue
        ids = _call_ids(message)
        if not ids or len(ids) != len(message["tool_calls"]):
            continue
        end = index + len(ids)
        observations = messages[index + 1:end + 1]
        received = [obs.get("tool_call_id") for obs in observations if obs.get("role") == "tool"]
        if Counter(ids) == Counter(received) and all(calls[key] == results[key] == 1 for key in ids):
            turns[index] = end
    return turns


def _case_states(events: list[dict], instance_id: str, message_count: int) -> dict[str, tuple[dict, int, int]]:
    states = {}
    for event in events:
        kind = event.get("event_type")
        error_id = event.get("error_id")
        span = event.get("message_range")
        if (event.get("schema_version") != 1 or event.get("instance_id") != instance_id
                or kind not in ("error_observed", "case_closed")
                or not isinstance(error_id, str) or not error_id
                or not isinstance(span, (list, tuple)) or len(span) != 2
                or any(type(index) is not int for index in span)):
            continue
        start, end = span
        if not 0 <= start <= end < message_count:
            continue
        states[error_id] = event, start, end
    return states


def _brief(value: object, limit: int) -> str:
    if isinstance(value, (list, tuple)):
        value = " | ".join(item for item in value if isinstance(item, str))
    if not isinstance(value, str):
        return ""
    value = " ".join(value.split())
    return value if len(value) <= limit else value[:limit - 3] + "..."


_SKIP_COMPACT_REASONS = {"tests_passed", "model_fixed"}
_SKIP_COMPACT_NOTES = {
    "tests returned 0",
    "a later command showed this error is gone",
    "local node passed, hidden tests unknown",
}
TOOL_STDOUT_HEAD = 800
TOOL_STDOUT_TAIL = 800
_TOOL_TRUNC = "\n...[truncated tool output]...\n"


def _compactable_closed(event: dict) -> bool:
    """Do not compact task/model_fixed spans; those are the failure evidence."""
    if event.get("close_reason") in _SKIP_COMPACT_REASONS:
        return False
    note = (event.get("summary") or "").strip()
    if note in _SKIP_COMPACT_NOTES:
        return False
    if event.get("close_reason") == "stale_probe":
        return is_env_signature(str(event.get("error_signature") or ""))
    return True


def _is_env_probe_event(event: dict) -> bool:
    signature = str(event.get("error_signature") or "")
    if signature.startswith("failed_tests:"):
        return False
    return is_env_signature(signature)


def _span_is_complete(start: int, end: int, turns: dict[int, int]) -> bool:
    cursor = start
    while cursor <= end and cursor in turns:
        cursor = turns[cursor] + 1
    return cursor == end + 1


def _compact_candidates(states: dict[str, tuple[dict, int, int]]) -> list[tuple[int, int, str, dict, bool]]:
    items = []
    for error_id, (event, start, end) in states.items():
        closed = event.get("event_type") == "case_closed" and event.get("closed") is True
        if closed and _compactable_closed(event):
            items.append((start, end, error_id, event, True))
        elif not closed and _is_env_probe_event(event):
            items.append((start, end, error_id, event, False))
    items.sort()
    return items


def _truncate_tool_message(message: dict) -> dict | None:
    if message.get("role") != "tool":
        return None
    content = message.get("content")
    if not isinstance(content, str):
        return None
    limit = TOOL_STDOUT_HEAD + TOOL_STDOUT_TAIL + len(_TOOL_TRUNC)
    if len(content) <= limit:
        return None
    extra = message.get("extra") if isinstance(message.get("extra"), dict) else {}
    code = extra.get("returncode") if extra else None
    prefix = f"[truncated tool output returncode={code}] " if code is not None else "[truncated tool output] "
    clipped = {**message, "content": prefix + content[:TOOL_STDOUT_HEAD] + _TOOL_TRUNC + content[-TOOL_STDOUT_TAIL:]}
    return clipped


def compact_context(
    messages: list[dict],
    events: list[dict],
    instance_id: str,
    config: EvictionConfig,
    *,
    query_index: int,
) -> QueryContext:
    """Build one query view without mutating the original messages or closure events."""
    sizes = [_measure(message) for message in messages]
    tokens = before_tokens = sum(size[0] for size in sizes)
    byte_count = before_bytes = sum(size[1] for size in sizes)
    replacements: dict[int, tuple[int, dict, dict]] = {}
    budget = config.context_token_budget
    assistants = [i for i, msg in enumerate(messages) if msg.get("role") == "assistant"]
    recent_start = assistants[max(0, len(assistants) - config.context_keep_recent_turns)] if assistants else 0
    protected_task: set[int] = set()
    if budget and tokens > budget:
        turns = _complete_turns(messages)
        states = _case_states(events, instance_id, len(messages))
        candidates = _compact_candidates(states)
        compact_ids = {item[2] for item in candidates}
        protected = {
            index
            for error_id, (event, start, end) in states.items() if error_id not in compact_ids
            for index in range(start, end + 1)
        }
        protected_task = set(protected)
        for start, end, error_id, event, closed in candidates:
            if tokens <= budget:
                break
            span = range(start, end + 1)
            if end >= recent_start or not protected.isdisjoint(span):
                continue
            if not _span_is_complete(start, end, turns):
                continue
            signature = _brief(event.get("error_signature"), 160)
            attempted = _brief(event.get("attempted_solution"), 220)
            outcome = _brief(event.get("outcome"), 150)
            note = _brief(event.get("summary") or ("not a verified fix" if not closed else ""), 300)
            details = [f"{label}: {value}" for label, value in (
                ("Error", signature), ("Attempt", attempted), ("Outcome", outcome), ("Note", note)
            ) if value]
            if not details:
                continue
            label = "[Closed failure history] " if closed else "[Env probe history] "
            summary = label + " ".join(details)
            message = {"role": "user", "content": summary}
            summary_tokens, summary_bytes = _measure(message)
            token_savings = sum(sizes[i][0] for i in span) - summary_tokens
            byte_savings = sum(sizes[i][1] for i in span) - summary_bytes
            if token_savings <= 0:
                continue
            record = {
                "schema_version": 1, "instance_id": instance_id, "event_type": "context_compacted",
                "error_id": error_id, "message_range": [start, end], "error_signature": signature or None,
                "attempted_solution": attempted or None, "outcome": outcome or None, "closed": closed,
                "summary": summary, "retrieval_hits": [], "query_index": query_index,
                "tokens_before": tokens, "tokens_after": tokens - token_savings,
                "tokenizer": TOKENIZER,
            }
            replacements[start] = end, message, record
            tokens -= token_savings
            byte_count -= byte_savings
            protected.update(span)

    view = []
    message_map = []
    truncated = 0
    index = 0
    while index < len(messages):
        if index in replacements:
            end, message, record = replacements[index]
            view.append(message)
            message_map.append({"message_range": [index, end], "error_id": record["error_id"], "message": message})
            index = end + 1
            continue
        original = messages[index]
        shown = original
        if (
            budget and tokens > budget
            and index < recent_start
            and index not in protected_task
            and original.get("role") == "tool"
        ):
            clipped = _truncate_tool_message(original)
            if clipped is not None:
                old_tokens, old_bytes = sizes[index]
                new_tokens, new_bytes = _measure(clipped)
                if new_tokens < old_tokens:
                    shown = clipped
                    tokens -= old_tokens - new_tokens
                    byte_count -= old_bytes - new_bytes
                    truncated += 1
        view.append(shown)
        message_map.append(index)
        index += 1
    retained_ids = [call_id for message in view for call_id in _call_ids(message)]
    compacted = [record | {"retained_tool_call_ids": retained_ids} for _, _, record in replacements.values()]
    return QueryContext(view, message_map, compacted, {
        "query_index": query_index, "raw_prefix_length": len(messages), "tokenizer": TOKENIZER,
        "tokens_before": before_tokens, "tokens_after": tokens,
        "message_json_bytes_before": before_bytes, "message_json_bytes_after": byte_count,
        "messages_before": len(messages), "messages_after": len(view),
        "removed_original_messages": len(messages) - len(view) + len(compacted),
        "summaries_inserted": len(compacted), "stdout_truncated": truncated,
        "budget": budget, "budget_met": not budget or tokens <= budget,
    })
