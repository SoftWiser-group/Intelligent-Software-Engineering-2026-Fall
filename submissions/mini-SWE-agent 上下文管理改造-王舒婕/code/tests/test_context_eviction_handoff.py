import json
from pathlib import Path

from context_eviction_agent import ContextEvictionAgent
from minisweagent.environments.local import LocalEnvironment
from minisweagent.models.test_models import DeterministicToolcallModel, make_toolcall_output
from minisweagent.run.benchmarks.utils.batch_progress import RunBatchProgressManager


class FixtureEnvironment(LocalEnvironment):
    def execute(self, action: dict, cwd: str = "") -> dict:
        code, output = {
            "probe": (1, "ImportError: module unavailable\n" + "traceback line\n" * 350),
            "verify": (0, "Import succeeded after restoring the expected module path"),
            "independent": (1, "AssertionError in another test"),
            "continue": (0, "Second failure still under investigation"),
        }[action["command"]]
        return {"returncode": code, "output": output, "exception_info": None}


class RecordingModel(DeterministicToolcallModel):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.received = []

    def query(self, messages: list[dict], **kwargs) -> dict:
        self.received.append([dict(message) for message in messages])
        messages[0]["content"] = "Provider changed the request copy"
        return super().query(messages, **kwargs)


class ExampleCombinedAgent(ContextEvictionAgent):
    """Fixture for the member-two hooks and the shared event contract."""

    def _emit(self, kind: str, error_id: str, message_range: list[int], **changes) -> None:
        self.component_events.append({
            "schema_version": 1, "instance_id": self.instance_id, "event_type": kind,
            "error_id": error_id, "message_range": message_range, "error_signature": None,
            "attempted_solution": None, "outcome": None, "closed": False, "summary": None,
            "retrieval_hits": [],
        } | changes)

    def before_query(self) -> None:
        if self.n_calls == 3:
            self.add_messages(self.model.format_message(role="user", content="Experience: retain the module path."))
            self._emit("experience_retrieved", "import", [2, 3], closed=True, retrieval_hits=["import"])

    def execute_actions(self, message: dict) -> list[dict]:
        start = len(self.raw_messages) - 1
        observations = super().execute_actions(message)
        span = [start, len(self.raw_messages) - 1]
        command = message["extra"]["actions"][0]["command"]
        observation = observations[0]["extra"]
        if command == "probe" and observation["returncode"] == 1:
            self.instance_memory["import"] = span
            self._emit("error_observed", "import", span, error_signature="ImportError")
        if command == "verify" and observation["returncode"] == 0:
            self._emit(
                "case_closed", "import", self.instance_memory["import"], closed=True,
                error_signature="ImportError", attempted_solution="Restore the expected module path",
                outcome="resolved", summary=observation["raw_output"],
            )
        if command == "independent":
            self._emit("error_observed", "assertion", span, error_signature="AssertionError")
        return observations


def _case(output: Path, budget: int) -> tuple[dict, list[list[dict]]]:
    outputs = [
        make_toolcall_output(None, [{
            "id": command, "type": "function",
            "function": {"name": "bash", "arguments": json.dumps({"command": command})},
        }], [{"command": command, "tool_call_id": command}])
        for command in ("probe", "verify", "independent", "continue")
    ]
    model = RecordingModel(outputs=outputs)
    progress = RunBatchProgressManager(1)
    progress.on_instance_start("handoff-fixture")
    agent = ExampleCombinedAgent(
        model, FixtureEnvironment(), progress_manager=progress, instance_id="handoff-fixture",
        system_template="Original system prompt", instance_template="{{ task }}",
        step_limit=4, cost_limit=0, output_path=output, context_token_budget=budget,
    )
    result = agent.run("Investigate both observed errors.")
    assert result["exit_status"] == "LimitsExceeded"
    saved = json.loads(output.read_text(encoding="utf-8"))
    return saved, model.received


def test_member_two_events_drive_full_query_and_trajectory_handoff(tmp_path: Path) -> None:
    off, off_queries = _case(tmp_path / "disabled.traj.json", 0)
    on, on_queries = _case(tmp_path / "enabled.traj.json", 400)
    events = on["component_events"]
    assert [event["event_type"] for event in events] == [
        "error_observed", "case_closed", "error_observed", "experience_retrieved", "context_compacted",
    ]
    assert [event["message_range"] for event in events[:3]] == [[2, 3], [2, 3], [6, 7]]
    assert events[-1]["query_index"] == 4
    assert events[-1]["retained_tool_call_ids"] == ["verify", "independent"]
    assert [[(msg["role"], msg["content"]) for msg in query] for query in on_queries[:3]] == [
        [(msg["role"], msg["content"]) for msg in query] for query in off_queries[:3]
    ]
    assert [message["tool_call_id"] for message in on_queries[3] if message["role"] == "tool"] == [
        "verify", "independent",
    ]
    assert "Import succeeded" in on_queries[3][2]["content"]
    assert on_queries[3][-1]["content"] == "Experience: retain the module path."
    assert off_queries[3][3]["tool_call_id"] == "probe"
    assert [(msg["role"], msg["content"]) for msg in on["messages"]] == [
        (msg["role"], msg["content"]) for msg in off["messages"]
    ]
    assert on["messages"][0]["content"] == "Original system prompt"
    assert on["messages"][3]["tool_call_id"] == "probe"
    assert on["context_eviction"]["queries"][-1]["tokens_after"] < off["context_eviction"]["queries"][-1]["tokens_after"]
    assert all(event["event_type"] != "context_compacted" for event in off["component_events"])
