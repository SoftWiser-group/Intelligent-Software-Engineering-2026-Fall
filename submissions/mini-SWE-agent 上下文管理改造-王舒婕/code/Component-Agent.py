"""Experience + context-eviction ComponentAgent."""
from pathlib import Path
import runpy
import sys

_pylib = Path(__file__).resolve().parents[1] / "runs" / "_pylib"
if _pylib.is_dir():
    sys.path.insert(0, str(_pylib))

from close_judge import CloseJudge, SubmitAdvisor
from context_eviction_agent import ContextEvictionAgent
from experience import HINT_SPEND_LIMIT, ExperienceBook, last_success_from_messages
from minisweagent.models import GLOBAL_MODEL_STATS
from minisweagent.run.benchmarks import swebench


class ComponentAgent(ContextEvictionAgent):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.book = ExperienceBook(self.instance_id)
        self.close_judge = CloseJudge(
            self.model,
            cost_limit=float(getattr(self.config, "cost_limit", 0.5) or 0.5),
            get_spent=lambda: self.cost,
            add_spent=self._add_judge_cost,
        )
        self.submit_advisor = SubmitAdvisor(
            self.model,
            cost_limit=float(getattr(self.config, "cost_limit", 0.5) or 0.5),
            get_spent=lambda: self.cost,
            add_spent=self._add_judge_cost,
        )

    def _add_judge_cost(self, cost: float) -> None:
        self.cost += float(cost or 0.0)
        if cost:
            GLOBAL_MODEL_STATS.add(cost)

    def run(self, task: str = "", **kwargs) -> dict:
        self.book.reset(self.instance_id)
        self.close_judge.reset()
        self.submit_advisor.reset()
        result = super().run(task, **kwargs)
        command, output, message_range = last_success_from_messages(self.messages or [])
        submitted = (result or {}).get("exit_status") == "Submitted"
        events = self.book.finish(
            command, output, message_range, judge=self.close_judge, stale_probes=submitted,
        )
        self.component_events.extend(events)
        self.instance_memory["cases"] = self.book.snapshot()["cases"]
        self.save(self.config.output_path)
        return result

    def before_query(self):
        stale = self.book.mark_stale_probes(
            self.messages,
            keep_recent_turns=self.eviction_config.context_keep_recent_turns,
        )
        self.component_events.extend(stale)
        advice = self.submit_advisor.advise(self.book.submit_context(float(self.cost or 0.0)))
        if advice == "submit":
            text = (
                "Experience (this instance only):\n"
                "- Cost is high. Submit the current git diff now. "
                "Do not start new probes or python -c scripts."
            )
            self.add_messages(self.model.format_message(role="user", content=text))
            self.component_events.append({
                "schema_version": 1, "instance_id": self.instance_id, "error_id": "submit-advisor",
                "event_type": "submit_advised", "message_range": [], "outcome": "submit",
                "closed": False, "summary": text, "retrieval_hits": [],
            })
        elif advice == "keep_going":
            text = (
                "Experience (this instance only):\n"
                "- Re-run only the original failing node. Do not start a new probe."
            )
            self.add_messages(self.model.format_message(role="user", content=text))
            self.component_events.append({
                "schema_version": 1, "instance_id": self.instance_id, "error_id": "submit-advisor",
                "event_type": "submit_advised", "message_range": [], "outcome": "keep_going",
                "closed": False, "summary": text, "retrieval_hits": [],
            })
        cost_limit = float(getattr(self.config, "cost_limit", 0.5) or 0.0)
        hint, events = self.book.retrieve(
            spent=float(self.cost or 0.0),
            spend_limit=HINT_SPEND_LIMIT if cost_limit > 0 else 0.0,
        )
        if hint:
            self.add_messages(self.model.format_message(role="user", content=hint))
            self.component_events.extend(events)
        if stale or hint:
            self.instance_memory["cases"] = self.book.snapshot()["cases"]

    def execute_actions(self, message):
        assistant_index = len(self.raw_messages) - 1
        observations = super().execute_actions(message)
        actions = list(message.get("extra", {}).get("actions") or [])
        message_range = [assistant_index, max(assistant_index, len(self.raw_messages) - 1)]
        events = self.book.observe_turn(actions, observations, message_range, judge=self.close_judge)
        self.component_events.extend(events)
        self.instance_memory["cases"] = self.book.snapshot()["cases"]
        return observations

    def serialize(self, *extra_dicts):
        return super().serialize(*extra_dicts, {"experience": self.book.snapshot()})


if __name__ == "__main__":
    swebench.ProgressTrackingAgent = ComponentAgent
    runpy.run_path(str(Path(__file__).with_name("Run-AgentBatch.py")), run_name="__main__")
