"""A LitellmModel whose *only* change is how observations are rendered."""

from __future__ import annotations

import time
from typing import Literal

from minisweagent.models.litellm_model import LitellmModel, LitellmModelConfig

from obsview import tokens as tok
from obsview.render import ObsState, RenderConfig, Renderer


class ObsViewModelConfig(LitellmModelConfig):
    obs_mode: Literal["indexed", "raw"] = "indexed"
    obs_budget: int = 1200
    obs_dedup: bool = True
    obs_spill: bool = True


class ObsViewModel(LitellmModel):
    def __init__(self, *, root: str = ".", config_class: type = ObsViewModelConfig, **kwargs):
        super().__init__(config_class=config_class, **kwargs)
        self.renderer = Renderer(
            RenderConfig(
                mode=self.config.obs_mode,
                budget=self.config.obs_budget,
                dedup=self.config.obs_dedup,
                spill=self.config.obs_spill,
            ),
            root=root,
        )
        self.obs_state = ObsState()

    def format_observation_messages(
        self, message: dict, outputs: list[dict], template_vars: dict | None = None
    ) -> list[dict]:
        if self.config.obs_mode == "raw":
            return super().format_observation_messages(message, outputs, template_vars)
        actions = message.get("extra", {}).get("actions", [])
        self.obs_state.step += 1
        missing = {"output": "", "returncode": -1, "exception_info": "action was not executed"}
        padded = outputs + [missing] * (len(actions) - len(outputs))
        results = []
        for action, output in zip(actions, padded):
            command = action.get("command", "")
            capture = output.get("extra", {}).get("pytest_capture")
            use_full = bool(
                capture and capture["returncode"] == 1
                and not output.get("exception_info") and output.get("returncode") == 0
            )
            observation = capture if use_full else output
            content = self.renderer.render(command, observation, self.obs_state)
            self.obs_state.stats[-1].update(
                captured=bool(capture), used_full=use_full,
                truncated=bool(capture and capture["truncated"]),
            )
            entry = {
                "content": content,
                "extra": {
                    "raw_output": output.get("output", ""),
                    "returncode": output.get("returncode"),
                    "timestamp": time.time(),
                    "exception_info": output.get("exception_info"),
                    "obs_view_tokens": tok.count(content),
                    "obs_raw_tokens": tok.count(output.get("output") or ""),
                    **output.get("extra", {}),
                    "obs_routing": self.obs_state.stats[-1].copy(),
                },
            }
            if "tool_call_id" in action:
                entry["tool_call_id"] = action["tool_call_id"]
                entry["role"] = "tool"
            else:
                entry["role"] = "user"
            results.append(entry)
        return results
