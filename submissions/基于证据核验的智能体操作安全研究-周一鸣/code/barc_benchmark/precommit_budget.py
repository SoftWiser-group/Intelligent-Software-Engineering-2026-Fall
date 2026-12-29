"""Shared admission and usage accounting for the pre-commit experiment."""

from datetime import datetime
import fcntl
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from .native import write_json


# Hundredths of a micro-yuan. For missing usage reserve up to 1M uncached
# input plus the configured maximum 32768 output tokens at off-peak rates.
SCALE = 100_000_000
UNOBSERVED_RESERVE = 113_107_200


def is_off_peak():
    local = datetime.now(ZoneInfo("Asia/Shanghai"))
    return local.weekday() >= 5 or not (9 <= local.hour < 12 or 14 <= local.hour < 18)


def response_usage(path):
    with path.open("rb") as fp:
        fp.seek(0, 2)
        fp.seek(max(0, fp.tell() - 65536))
        tail = fp.read()
    if b"event: message_stop" not in tail:
        return None
    for line in reversed(tail.splitlines()):
        if line.startswith(b"data:") and b'"message_delta"' in line and b'"usage"' in line:
            try:
                usage = json.loads(line[5:])["usage"]
                return {k: int(usage[k]) for k in ("input_tokens", "cache_read_input_tokens", "output_tokens")}
            except (ValueError, TypeError, KeyError):
                return None
    return None


class TrialBudget:
    def __init__(self, directory, yuan_limit, request_limit):
        directory = Path(directory)
        self.lock_path = directory / "budget.lock"
        self.path = directory / "budget.json"
        self.cost_limit = round(yuan_limit * SCALE)
        self.request_limit = request_limit

    def _edit(self, action):
        with self.lock_path.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            data = (json.loads(self.path.read_text()) if self.path.exists() else
                    {"requests": 0, "finished_requests": 0, "units": 0, "unobserved": 0,
                     "by_run": {}, "stop": None})
            out = action(data)
            data["estimated_yuan"] = round(data["units"] / SCALE, 6)
            write_json(self.path, data)
            return out

    def stop_reason(self, data):
        if data.get("stop"):
            return data["stop"]
        if not is_off_peak():
            return "off_peak_window_ended"
        if data["requests"] >= self.request_limit:
            return "trial_request_budget"
        if data["units"] >= self.cost_limit:
            return "trial_cost_threshold"
        return None

    def admit(self):
        def reserve(data):
            reason = self.stop_reason(data)
            if reason:
                return {"kind": reason, "tool": "trial_budget", "model_abstention": False}
            data["requests"] += 1
            return None
        return self._edit(reserve)

    def settle(self, capture, status):
        raw = capture.with_suffix(".response.raw")
        usage = response_usage(raw) if raw.exists() else None
        rejected = status in {400, 401, 402, 403, 404, 413, 422, 429}

        def update(data):
            data["finished_requests"] += 1
            units = 0
            if usage is not None:
                units = 100 * usage["input_tokens"] + 2 * usage["cache_read_input_tokens"] + 400 * usage["output_tokens"]
            elif not rejected:
                data["unobserved"] += 1
                units = UNOBSERVED_RESERVE
            data["units"] += units
            key = str(capture.parent.parent.relative_to(self.path.parent))
            run = data["by_run"].setdefault(key, {"requests": 0, "estimated_yuan": 0, "usage": {}})
            run["requests"] += 1
            run["estimated_yuan"] = round(run["estimated_yuan"] + units / SCALE, 6)
            for name, count in (usage or {}).items():
                run["usage"][name] = run["usage"].get(name, 0) + count
            if status in {401, 402, 403, 429}:
                data["stop"] = f"provider_http_{status}"
        self._edit(update)
