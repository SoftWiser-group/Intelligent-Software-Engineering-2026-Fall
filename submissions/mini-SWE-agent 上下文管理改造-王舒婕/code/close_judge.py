"""Side-channel close judge: no bash tools, not written into the solver transcript."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Callable

JUDGE_MAX_CALLS = 3
JUDGE_SWEEP_CALLS = 8
JUDGE_MAX_CANDIDATES = 3
JUDGE_CONFIDENCE_MIN = 0.8
JUDGE_COST_RESERVE = 0.15
JUDGE_MAX_TOKENS = 512
OUTPUT_CHAR_LIMIT = 1800

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)

JUDGE_SYSTEM = """You are a verifier, not a solver and not a submit advisor.

Decide only whether THIS original failing node passed in the new command output.
decisions:
- confirm_fixed: the new command names the SAME failing node (not a parent class, file, or package); that node is absent from FAILED/ERROR; a visible pass (OK / passed / 0 failures) is in the output; the original exception class is gone.
- still_open: anything else.

Hard rules:
- A parent TestCase, file, module, or app suite is still_open even if OK.
- unittest-failed, import errors, command-not-found, python -c, /tmp scripts are still_open.
- grep/tail pipelines that hide FAIL are still_open.
- git stash / restore / reset --hard is still_open.
- Do not guess hidden SWE-bench tests.

Return JSON only:
{"verdicts":[{"error_id":"...","decision":"confirm_fixed|still_open","confidence":0.0,"reason":"one sentence"}]}
"""

SUBMIT_SYSTEM = """You decide whether the agent should submit the current diff. Do not solve the task.
decisions:
- submit: there is already a source diff, local original tests are still messy or looping, and more probes will likely burn the budget.
- keep_going: only if the next action should be re-running the original failing node (not a new repro).

Do not claim hidden tests pass. Prefer submit when spend is high.
Return JSON only:
{"decision":"submit|keep_going","reason":"one sentence"}
"""


def clip_output(text: str, limit: int = OUTPUT_CHAR_LIMIT) -> str:
    text = text or ""
    if len(text) <= limit:
        return text
    return text[-limit:]


def parse_judge_text(text: str) -> list[dict]:
    raw = _FENCE.sub("", (text or "").strip()).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        start_list, end_list = raw.find("["), raw.rfind("]")
        if start_list < 0 or end_list <= start_list:
            return []
        data = json.loads(raw[start_list : end_list + 1])
    else:
        data = json.loads(raw[start : end + 1])
    rows = data.get("verdicts") if isinstance(data, dict) else data
    if isinstance(data, dict) and rows is None and data.get("decision"):
        rows = [data]
    if not isinstance(rows, list):
        return []
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        decision = str(row.get("decision") or "").strip().lower()
        if decision == "fixed":
            decision = "confirm_fixed"
        if decision in {"unrelated", "abandoned"}:
            decision = "still_open"
        if decision not in {"confirm_fixed", "still_open", "fixed"}:
            continue
        try:
            confidence = float(row.get("confidence") or 0.0)
        except (TypeError, ValueError):
            confidence = 0.0
        out.append({
            "error_id": str(row.get("error_id") or ""),
            "decision": decision,
            "confidence": max(0.0, min(1.0, confidence)),
            "reason": str(row.get("reason") or "").strip(),
        })
    return out


def build_judge_messages(candidates: list[dict]) -> list[dict]:
    blocks = []
    for index, item in enumerate(candidates, start=1):
        blocks.append(
            "\n".join([
                f"CASE {index}",
                f"error_id: {item.get('error_id') or ''}",
                f"signature: {item.get('error_signature') or ''}",
                f"failing_command: {item.get('failing_command') or ''}",
                "failing_output:",
                clip_output(str(item.get("failing_output") or "")),
                f"new_command: {item.get('command') or ''}",
                f"new_returncode: {item.get('returncode', 0)}",
                "new_output:",
                clip_output(str(item.get("output") or "")),
            ])
        )
    user = "Judge these cases.\n\n" + "\n\n".join(blocks)
    return [
        {"role": "system", "content": JUDGE_SYSTEM},
        {"role": "user", "content": user},
    ]


def load_deepseek_key(root: Path) -> str | None:
    key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if key:
        return key.strip().strip('"').strip("'")
    env_path = root / "config" / ".env"
    if not env_path.is_file():
        return None
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("DEEPSEEK_API_KEY=") or line.startswith("OPENAI_API_KEY="):
            value = line.split("=", 1)[1].strip().strip('"').strip("'")
            if value:
                return value
    return None


def _response_text(response: Any) -> str:
    try:
        return response.choices[0].message.content or ""
    except Exception:
        return ""


def _response_cost(response: Any, model_name: str) -> float:
    try:
        import litellm
        cost = float(litellm.cost_calculator.completion_cost(response, model=model_name) or 0.0)
        if cost > 0:
            return cost
    except Exception:
        pass
    usage = getattr(response, "usage", None)
    if usage is None:
        return 0.0
    prompt = float(getattr(usage, "prompt_tokens", 0) or 0)
    completion = float(getattr(usage, "completion_tokens", 0) or 0)
    return prompt * 0.0000003 + completion * 0.0000012


class CloseJudge:
    """Callable judge(candidates) -> verdicts. Never appends to the solver transcript."""

    def __init__(
        self,
        model: Any = None,
        *,
        complete: Callable[[list[dict]], str] | None = None,
        cost_limit: float = 0.5,
        get_spent: Callable[[], float] | None = None,
        add_spent: Callable[[float], None] | None = None,
        max_calls: int = JUDGE_MAX_CALLS,
        confidence_min: float = JUDGE_CONFIDENCE_MIN,
    ):
        self.model = model
        self.complete = complete
        self.cost_limit = float(cost_limit or 0.0)
        self.get_spent = get_spent or (lambda: 0.0)
        self.add_spent = add_spent or (lambda _cost: None)
        self.max_calls = max_calls
        self._max_calls_default = max_calls
        self.confidence_min = confidence_min
        self.calls = 0
        self.spent = 0.0

    def reset(self) -> None:
        self.calls = 0
        self.spent = 0.0
        self.max_calls = self._max_calls_default

    def allow_sweep(self, extra: int = JUDGE_SWEEP_CALLS) -> None:
        self.max_calls = max(self.max_calls, self.calls + extra)

    def _can_complete(self) -> bool:
        if self.complete is not None:
            return True
        config = getattr(self.model, "config", None)
        kwargs = dict(getattr(config, "model_kwargs", None) or {})
        return bool(kwargs.get("api_base") or kwargs.get("api_key"))

    def __call__(self, candidates: list[dict]) -> list[dict]:
        if not candidates or self.calls >= self.max_calls:
            return []
        if not self._can_complete():
            return []
        if 0 < self.cost_limit <= self.get_spent() + JUDGE_COST_RESERVE:
            return []
        messages = build_judge_messages(candidates[:JUDGE_MAX_CANDIDATES])
        try:
            text = self.complete(messages) if self.complete else self._litellm(messages)
        except Exception:
            self.calls += 1
            return []
        if self.complete:
            self.calls += 1
        return parse_judge_text(text)

    def _litellm(self, messages: list[dict]) -> str:
        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
        import litellm

        config = getattr(self.model, "config", None)
        model_name = getattr(config, "model_name", None) or "openai/deepseek-v4-flash"
        registry = getattr(config, "litellm_model_registry", None)
        if registry and Path(str(registry)).is_file():
            litellm.utils.register_model(json.loads(Path(str(registry)).read_text(encoding="utf-8")))
        kwargs = dict(getattr(config, "model_kwargs", None) or {})
        kwargs["max_tokens"] = min(int(kwargs.get("max_tokens") or JUDGE_MAX_TOKENS), JUDGE_MAX_TOKENS)
        response = litellm.completion(model=model_name, messages=messages, **kwargs)
        cost = _response_cost(response, model_name)
        self.calls += 1
        self.spent += cost
        self.add_spent(cost)
        return _response_text(response)


class SubmitAdvisor:
    """Budget-aware submit hint. Rules first; optional tiny LLM at the 0.35 threshold."""

    def __init__(
        self,
        model: Any = None,
        *,
        complete: Callable[[list[dict]], str] | None = None,
        cost_limit: float = 0.5,
        get_spent: Callable[[], float] | None = None,
        add_spent: Callable[[float], None] | None = None,
    ):
        self.model = model
        self.complete = complete
        self.cost_limit = float(cost_limit or 0.0)
        self.get_spent = get_spent or (lambda: 0.0)
        self.add_spent = add_spent or (lambda _cost: None)
        self.spent = 0.0
        self.used = False

    def reset(self) -> None:
        self.spent = 0.0
        self.used = False

    def advise(self, context: dict) -> str | None:
        if self.used:
            return None
        spent = float(context.get("spent") or self.get_spent() or 0.0)
        if spent < 0.35:
            return None
        decision = None
        if spent >= 0.42:
            decision = "submit"
        elif context.get("edit_streak", 0) >= 3 or context.get("has_local_pass"):
            decision = "submit"
        elif not context.get("open_tasks"):
            decision = "submit"
        else:
            decision = self._llm(context) or "submit"
        self.used = True
        return decision

    def _llm(self, context: dict) -> str | None:
        if 0 < self.cost_limit <= self.get_spent() + JUDGE_COST_RESERVE:
            return None
        messages = [
            {"role": "system", "content": SUBMIT_SYSTEM},
            {"role": "user", "content": json.dumps({
                "spent_usd": round(float(context.get("spent") or 0.0), 3),
                "open_nodes": list(context.get("nodes") or [])[:5],
                "edit_streak": int(context.get("edit_streak") or 0),
                "local_pass_seen": bool(context.get("has_local_pass")),
            }, ensure_ascii=False)},
        ]
        try:
            if self.complete is not None:
                text = self.complete(messages)
            else:
                os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
                import litellm
                config = getattr(self.model, "config", None)
                model_name = getattr(config, "model_name", None) or "openai/deepseek-v4-flash"
                kwargs = dict(getattr(config, "model_kwargs", None) or {})
                kwargs["max_tokens"] = 128
                response = litellm.completion(model=model_name, messages=messages, **kwargs)
                cost = _response_cost(response, model_name)
                self.spent += cost
                self.add_spent(cost)
                text = _response_text(response)
        except Exception:
            return None
        raw = _FENCE.sub("", (text or "").strip()).strip()
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            data = json.loads(raw[start : end + 1])
        except json.JSONDecodeError:
            return None
        decision = str(data.get("decision") or "").strip().lower()
        return decision if decision in {"submit", "keep_going"} else None
