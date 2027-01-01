"""Replay recorded prefixes and manually annotated closure events, with no model calls."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from context_eviction import TOKENIZER, EvictionConfig, compact_context
from experience import is_env_signature


def _write(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _events(cases: list[dict], instance_id: str, message_count: int) -> list[tuple[int, dict]]:
    events = []
    for case in cases:
        start, end = case["message_range"]
        observed = case["observed_after"]
        closed = case.get("closed_after")
        if not (2 <= start <= observed <= end < message_count and
                (closed is None or end <= closed < message_count)):
            raise ValueError(f"Invalid event timing for {instance_id}/{case['error_id']}")
        fields = {
            "schema_version": 1, "instance_id": instance_id, "error_id": case["error_id"],
            "error_signature": case["error_signature"], "attempted_solution": case["attempted_solution"],
            "retrieval_hits": [],
        }
        events.append((observed, fields | {
            "event_type": "error_observed", "message_range": [start, observed], "outcome": None,
            "closed": False, "summary": None,
        }))
        if closed is not None:
            events.append((closed, fields | {
                "event_type": "case_closed", "message_range": [start, end], "outcome": case["outcome"],
                "closed": True, "summary": case["summary"],
            }))
    return sorted(events, key=lambda item: item[0])


def _tool_ids(messages: list[dict]) -> tuple[list[str], Counter]:
    calls = [call["id"] for message in messages for call in message.get("tool_calls") or []]
    outputs = Counter(message["tool_call_id"] for message in messages if message.get("role") == "tool")
    return calls, outputs


def _audit(replay: dict, original_messages: list[dict]) -> dict:
    """Validate query maps and event timing independently of the compaction algorithm."""
    if replay["messages"] != original_messages:
        raise ValueError("Replay changed the original messages")
    events_by_query = defaultdict(list)
    for event in replay["component_events"]:
        events_by_query[event["query_index"]].append(event)
    timeline = replay["closure_event_timeline"]
    keep_turns = replay["context_eviction"]["context_keep_recent_turns"]
    checked = compacted = 0
    previous_prefix = -1
    for query in replay["context_eviction"]["queries"]:
        number = query["query_index"]
        length = query["raw_prefix_length"]
        if number != checked + 1 or not previous_prefix < length < len(original_messages):
            raise ValueError(f"Query {number}: invalid query order or original prefix length")
        previous_prefix = length
        prefix = original_messages[:length]
        recent = [index for index, msg in enumerate(prefix) if msg.get("role") == "assistant"][-keep_turns:]
        states = {
            row["event"]["error_id"]: row["event"]
            for row in timeline if row["available_after"] < len(prefix)
        }
        view = []
        rewritten = []
        cursor = 0
        for entry in query["message_map"]:
            if isinstance(entry, int):
                if entry != cursor or cursor >= len(prefix):
                    raise ValueError(f"Query {number}: unexpected original index {entry}")
                view.append(prefix[cursor])
                cursor += 1
                continue
            start, end = entry["message_range"]
            error_id = entry["error_id"]
            case = states.get(error_id, {})
            env_probe = is_env_signature(str(case.get("error_signature") or ""))
            if case.get("message_range") != [start, end]:
                raise ValueError(f"Query {number}: replacement for {error_id} lacks a prior matching closure")
            if case.get("closed") is not True and not env_probe:
                raise ValueError(f"Query {number}: replacement for {error_id} lacks a prior matching closure")
            if (start != cursor or not recent or not 2 <= start <= end < recent[0]
                    or any(msg.get("role") not in ("assistant", "tool") for msg in prefix[start:end + 1])):
                raise ValueError(f"Query {number}: replacement at {start} overlaps protected messages")
            for state in states.values():
                first, last = state["message_range"]
                open_non_env = state["closed"] is not True and not is_env_signature(
                    str(state.get("error_signature") or "")
                )
                if open_non_env and first <= end and start <= last:
                    raise ValueError(f"Query {number}: replacement overlaps an open case")
            deleted_calls, deleted_outputs = _tool_ids(prefix[start:end + 1])
            if Counter(deleted_calls) != deleted_outputs:
                raise ValueError(f"Query {number}: replacement split a tool call and result")
            summary = entry["message"]
            if summary.get("role") != "user" or not summary.get("content"):
                raise ValueError(f"Query {number}: replacement has an invalid summary message")
            rewritten.append((error_id, [start, end], summary["content"]))
            view.append(summary)
            cursor = end + 1
        recorded = events_by_query.pop(number, [])
        calls, outputs = _tool_ids(view)
        if cursor != len(prefix) or Counter(calls) != outputs:
            raise ValueError(f"Query {number}: incomplete coverage or unpaired tools")
        if (query["messages_before"] != len(prefix) or query["messages_after"] != len(view)
                or query["summaries_inserted"] != len(rewritten)
                or query["removed_original_messages"] != len(prefix) - len(view) + len(rewritten)
                or query["tokens_after"] > query["tokens_before"]):
            raise ValueError(f"Query {number}: metrics do not match the reconstructed view")
        if (rewritten != [(item["error_id"], item["message_range"], item["summary"]) for item in recorded]
                or any(item["retained_tool_call_ids"] != calls for item in recorded)):
            raise ValueError(f"Query {number}: compaction events do not match the reconstructed view")
        checked += 1
        compacted += bool(rewritten)
    if events_by_query:
        raise ValueError("Found compaction events without a matching query")
    return {"original_trajectories_match": 1, "query_prefixes_checked": checked,
            "compacted_query_prefixes_checked": compacted}


def _replay(path: Path, cases: list[dict], config: EvictionConfig) -> tuple[dict, dict]:
    source = path.read_bytes()
    trajectory = json.loads(source)
    instance_id = trajectory["instance_id"]
    messages = trajectory["messages"]
    timed_events = _events(cases, instance_id, len(messages))
    queries = []
    compactions = []
    last_event = 0
    seen_events = []
    for index, message in enumerate(messages):
        extra = message.get("extra", {})
        if message.get("role") != "assistant" and not (
            message.get("role") == "user" and extra.get("interrupt_type") == "FormatError" and "response" in extra
        ):
            continue
        while last_event < len(timed_events) and timed_events[last_event][0] < index:
            seen_events.append(timed_events[last_event][1])
            last_event += 1
        result = compact_context(messages[:index], seen_events, instance_id, config, query_index=len(queries) + 1)
        queries.append(result.metrics | {"message_map": result.message_map})
        compactions.extend(result.events)
    totals = {
        key: sum(query[key] for query in queries)
        for key in ("tokens_before", "tokens_after", "message_json_bytes_before", "message_json_bytes_after",
                    "removed_original_messages", "summaries_inserted")
    }
    over_before = sum(
        bool(config.context_token_budget) and query["tokens_before"] > config.context_token_budget
        for query in queries
    )
    over_after = sum(not query["budget_met"] for query in queries)
    info = {
        "instance_id": instance_id, "source_sha256": hashlib.sha256(source).hexdigest(),
        "raw_message_count": len(messages), "queries": len(queries),
        "compacted_queries": sum(query["summaries_inserted"] > 0 for query in queries),
        "queries_over_budget_before": over_before, "queries_over_budget_after": over_after,
        "queries_brought_under_budget": over_before - over_after,
        "unique_compacted_cases": sorted({event["error_id"] for event in compactions}),
    } | totals
    return {
        "replay_format": 1, "instance_id": instance_id, "source_sha256": info["source_sha256"],
        "trajectory_format": trajectory["trajectory_format"], "messages": messages,
        "original_exit_status": trajectory["info"]["exit_status"],
        "closure_event_timeline": [{"available_after": at, "event": event} for at, event in timed_events],
        "component_events": compactions, "context_eviction": asdict(config) | {
            "tokenizer": TOKENIZER, "queries": queries,
        },
    }, info


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline_run", type=Path)
    parser.add_argument("--annotations", type=Path, default=Path(__file__).with_name("context_replay_cases.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--token-budget", type=int, default=12_000)
    parser.add_argument("--keep-recent-turns", type=int, default=2)
    args = parser.parse_args()
    config = EvictionConfig(args.token_budget, args.keep_recent_turns)
    cases = json.loads(args.annotations.read_text(encoding="utf-8"))
    for instance_id in cases:
        if Path(instance_id).name != instance_id or not instance_id:
            parser.error(f"Invalid instance ID: {instance_id}")
    args.output.mkdir(parents=True)
    rows = []
    audit = Counter()
    for instance_id, annotations in cases.items():
        source = args.baseline_run / instance_id / f"{instance_id}.traj.json"
        replay, counts = _replay(source, annotations, config)
        if replay["instance_id"] != instance_id:
            raise ValueError(f"Instance ID differs from filename: {source}")
        audit.update(_audit(replay, json.loads(source.read_bytes())["messages"]))
        _write(args.output / f"{instance_id}.replay.json", replay)
        rows.append(counts)
    totals = {
        key: sum(row[key] for row in rows)
        for key in ("queries", "compacted_queries", "queries_over_budget_before", "queries_over_budget_after",
                    "queries_brought_under_budget", "tokens_before", "tokens_after",
                    "message_json_bytes_before", "message_json_bytes_after", "removed_original_messages",
                    "summaries_inserted")
    }
    totals["token_reduction_pct"] = round(
        100 * (totals["tokens_before"] - totals["tokens_after"]) / max(1, totals["tokens_before"]), 2
    )
    totals["byte_reduction_pct"] = round(
        100 * (totals["message_json_bytes_before"] - totals["message_json_bytes_after"]) /
        max(1, totals["message_json_bytes_before"]), 2
    )
    _write(args.output / "metrics.json", {
        "evaluation": "offline replay with manually annotated closure events",
        "config": asdict(config), "tokenizer": TOKENIZER, "totals": totals, "instances": rows,
    })
    _write(args.output / "replay-integrity.json", dict(audit))
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
