import json
import runpy
from pathlib import Path

import pytest

from context_eviction import EvictionConfig, compact_context


def turn(*ids: str, content: str = "failed execution " * 300) -> list[dict]:
    return [
        {"role": "assistant", "content": None, "tool_calls": [{"id": call_id} for call_id in ids]},
        *[{"role": "tool", "tool_call_id": call_id, "content": content} for call_id in ids],
    ]


def case(error_id: str, start: int, end: int, **changes: object) -> dict:
    return {
        "schema_version": 1, "instance_id": "task", "error_id": error_id,
        "event_type": "case_closed", "message_range": [start, end],
        "error_signature": "AssertionError", "attempted_solution": ["Changed input conversion"],
        "outcome": "rolled_back", "closed": True, "summary": "Original conversion restored.",
        "retrieval_hits": [],
    } | changes


PROMPTS = [{"role": "system", "content": "System"}, {"role": "user", "content": "Original task"}]


def test_complete_parallel_turn_is_replaced_and_raw_history_is_preserved() -> None:
    raw = PROMPTS + turn("a", "b") + turn("c") + turn("d") + turn("e")
    serialized = json.dumps(raw)
    events = [case("old-failure", 2, 4), case("recent", 7, 8)]
    result = compact_context(raw, events, "task", EvictionConfig(100, 2), query_index=4)
    assert json.dumps(raw) == serialized
    assert result.messages[:2] == PROMPTS
    assert result.messages[3:] == raw[5:]
    assert "AssertionError" in result.messages[2]["content"]
    assert "Original conversion restored." in result.messages[2]["content"]
    assert result.events[0]["retained_tool_call_ids"] == ["c", "d", "e"]
    assert result.events[0]["message_range"] == [2, 4]
    assert result.events[0]["query_index"] == 4
    assert result.metrics["removed_original_messages"] == 3
    assert result.metrics["tokens_after"] < result.metrics["tokens_before"]
    assert result.metrics["message_json_bytes_after"] < result.metrics["message_json_bytes_before"]
    assert result.metrics["budget_met"] is False


@pytest.mark.parametrize(("events",), [
    ([case("partial-assistant", 2, 3)],),
    ([case("only-result", 3, 4)],),
    ([case("task-is-protected", 1, 4)],),
    ([case("other-task", 2, 4, instance_id="other")],),
    ([case("reopened", 2, 4), case("reopened", 2, 3, event_type="error_observed", closed=False)],),
    ([case("overlap", 2, 4), case("open", 3, 3, event_type="error_observed", closed=False)],),
    ([case("unknown-status", 2, 4, closed="true")],),
    ([case("outside-raw-history", 2, 999)],),
])
def test_ineligible_cases_keep_all_original_messages(events: list[dict]) -> None:
    raw = PROMPTS + turn("a", "b") + turn("c") + turn("d")
    result = compact_context(raw, events, "task", EvictionConfig(100, 1), query_index=3)
    assert result.messages == raw
    assert result.message_map == list(range(len(raw)))
    assert result.events == []
    assert result.metrics["tokens_before"] == result.metrics["tokens_after"]


def test_overlapping_closed_cases_only_replace_one_copy() -> None:
    raw = PROMPTS + turn("a") + turn("b") + turn("c") + turn("d")
    events = [case("first", 2, 5), case("overlap", 4, 7)]
    result = compact_context(raw, events, "task", EvictionConfig(100, 1), query_index=4)
    assert [event["error_id"] for event in result.events] == ["first"]
    assert result.messages[3:] == raw[6:]
    summary = result.message_map[2]
    assert summary["message_range"] == [2, 5]
    assert summary["message"] == result.messages[2]


def test_disabled_sufficient_budget_and_nonshrinking_summary_leave_input_intact() -> None:
    raw = PROMPTS + turn("short", content="x") + turn("recent")
    events = [case("short", 2, 3, summary="A" * 300)]
    for budget in (0, 50_000, 1):
        result = compact_context(raw, events, "task", EvictionConfig(budget, 1), query_index=2)
        assert result.messages == raw
        assert result.events == []


def test_duplicate_tool_id_across_turns_blocks_eviction() -> None:
    raw = PROMPTS + turn("duplicate") + turn("duplicate") + turn("recent")
    result = compact_context(raw, [case("would-orphan", 2, 3)], "task", EvictionConfig(1, 1), query_index=3)
    assert result.messages == raw
    assert result.events == []


@pytest.mark.parametrize(("damage", "error"), [
    ("premature_closure", "lacks a prior matching closure"),
    ("missing_tool_result", "incomplete coverage or unpaired tools"),
])
def test_replay_audit_rejects_tampered_evidence(tmp_path: Path, damage: str, error: str) -> None:
    script = runpy.run_path(str(Path(__file__).resolve().parents[1] / "Replay-ContextEviction.py"))
    raw = PROMPTS + turn("failed") + turn("recent") + turn("next")
    source = tmp_path / "record.traj.json"
    source.write_text(json.dumps({
        "instance_id": "task", "trajectory_format": "mini-swe-agent-1.1",
        "info": {"exit_status": "Submitted"}, "messages": raw,
    }), encoding="utf-8")
    replay, counts = script["_replay"](
        source, [case("closed", 2, 3, observed_after=3, closed_after=3)], EvictionConfig(100, 1)
    )
    assert counts["compacted_queries"] == 1
    assert script["_audit"](replay, raw)["query_prefixes_checked"] == 3
    if damage == "premature_closure":
        replay["closure_event_timeline"][-1]["available_after"] = 6
    else:
        replay["context_eviction"]["queries"][-1]["message_map"].remove(5)
    with pytest.raises(ValueError, match=error):
        script["_audit"](replay, raw)


def test_inherited_query_passes_compacted_view_but_saves_full_trajectory(tmp_path: Path) -> None:
    from context_eviction_agent import ContextEvictionAgent
    from minisweagent.environments.local import LocalEnvironment
    from minisweagent.exceptions import LimitsExceeded
    from minisweagent.models.test_models import DeterministicToolcallModel, make_toolcall_output
    from minisweagent.run.benchmarks.utils.batch_progress import RunBatchProgressManager

    class RecordingModel(DeterministicToolcallModel):
        def query(self, messages: list[dict[str, str]], **kwargs) -> dict:
            self.received = messages.copy()
            return super().query(messages, **kwargs)

    response = make_toolcall_output("continue", [{"id": "next"}], [])
    model = RecordingModel(outputs=[response])
    agent = ContextEvictionAgent(
        model, LocalEnvironment(), progress_manager=RunBatchProgressManager(1), instance_id="task",
        system_template="System", instance_template="Task", step_limit=1, cost_limit=0,
        context_token_budget=100, context_keep_recent_turns=1,
    )
    raw = PROMPTS + turn("closed") + turn("recent")
    agent.add_messages(*raw)
    agent.component_events.append(case("closed", 2, 3))
    assert agent.query()["content"] == "continue"
    assert model.received[:2] == PROMPTS
    assert model.received[2]["content"].startswith("[Closed failure history]")
    assert model.received[3:] == raw[4:]
    assert agent.raw_messages[:-1] == raw
    assert agent.raw_messages[-1]["content"] == "continue"
    with pytest.raises(LimitsExceeded):
        agent.query()
    assert agent.n_calls == 1
    assert agent.cost == 1
    dest = tmp_path / "instance.traj.json"
    agent.save(dest, {"instance_id": "task"})
    serialized = json.loads(dest.read_text(encoding="utf-8"))
    assert serialized["messages"] == agent.raw_messages
    assert len(serialized["context_eviction"]["queries"]) == 1
    assert serialized["component_events"][-1]["event_type"] == "context_compacted"
