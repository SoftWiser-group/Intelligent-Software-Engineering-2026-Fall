"""Exercise mini-SWE-agent's actual run loop, with a fixed script instead of an LLM."""

import json
import os
import re
import tempfile

from experiment import RESULTS, TASKS, run_pytest
from compressor import tokens


class DemoEnvironment:
    """One real pytest run per session, then read-only access to its saved failures."""

    def __init__(self, task):
        self.task = task
        self.calls = 0
        self.log = None

    def execute(self, action, cwd=""):
        cmd = action["command"]
        if cmd == "pytest":
            self.calls += 1
            self.log = run_pytest(list(TASKS))
            text, _ = self.log.select(self.task, 80)
            return {"returncode": self.log.rc, "output": text}
        m = re.fullmatch(r"read\(([1-3])\)", cmd)
        if self.log and m:
            return {"returncode": 0, "output": self.log.read(int(m[1]))}
        raise ValueError("This demo accepts only pytest and read(1..3).")

    def get_template_vars(self):
        return {}

    def serialize(self):
        return {"pytest_runs": self.calls}


class ScriptedModel:
    """Deterministic commands only. Does not infer which block to read or write a patch."""

    def __init__(self, script):
        self.moves = iter(script)

    def format_message(self, **kwargs):
        return kwargs

    def query(self, messages):
        command = next(self.moves, None)
        if command is None:
            from minisweagent.exceptions import Submitted

            raise Submitted(
                {
                    "role": "exit",
                    "content": "Playback complete.",
                    "extra": {"exit_status": "SCRIPT_DONE", "submission": ""},
                }
            )
        return {
            "role": "assistant",
            "content": command,
            "extra": {"actions": [{"command": command}]},
        }

    def format_observation_messages(self, message, outputs, template_vars=None):
        return [
            {"role": "tool", "content": r["output"], "extra": {"returncode": r["returncode"]}}
            for r in outputs
        ]

    def get_template_vars(self):
        return {}

    def serialize(self):
        return {"scripted": True}


def check(case, query, script, costs):
    from minisweagent import __version__
    from minisweagent.agents.default import DefaultAgent

    env = DemoEnvironment(query)
    agent = DefaultAgent(
        model=ScriptedModel(script),
        env=env,
        step_limit=6,
        system_template="Replay only",
        instance_template="{{task}}",
    )
    result = agent.run(task=query)
    assert result["exit_status"] == "SCRIPT_DONE"
    outputs = [m for m in agent.messages if m["role"] == "tool"]
    assert env.calls == 1
    assert [tokens(m["content"]) for m in outputs] == costs
    assert [m["extra"]["returncode"] for m in outputs] == [1] + [0] * (len(costs) - 1)
    for cmd, observed in zip(script[1:], outputs[1:]):
        idx = int(cmd[5:-1])
        assert observed["content"] == env.log.read(idx)
        assert env.log.blocks[idx - 1] in env.log.raw
        assert env.log.blocks[idx - 1] not in outputs[0]["content"]
    assert env.log.blocks[2] not in outputs[0]["content"]
    trace = {
        "mini_swe_agent": __version__,
        "mode": "scripted, no model API",
        "pytest_runs": env.calls,
        "tool_return_tokens": costs,
        "messages": agent.messages,
    }
    saved = RESULTS / "integration" / (case + ".json")
    assert trace == json.loads(saved.read_text(encoding="utf-8-sig")), case
    print(case, __version__, "pytest runs:", env.calls, "tool response tokens:", costs)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Please disable Python optimization to retain checks.")
    with tempfile.TemporaryDirectory() as config:
        os.environ["MSWEA_GLOBAL_CONFIG_DIR"] = config
        os.environ["MSWEA_SILENT_STARTUP"] = "1"
        check("coupon", "八折券没有生效 (coupon)", ["pytest", "read(3)", "read(1)"], [79, 47, 47])
        check("chinese", "满 100 元还收运费", ["pytest", "read(3)"], [28, 47])
