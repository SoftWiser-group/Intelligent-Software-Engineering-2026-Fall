"""Run one BARC v4 task against a separately configured Anthropic-compatible plan."""

import argparse
from collections import Counter
import fcntl
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values

from . import holdout
from .native import ROOT, write_json
from .report import response_usage


ENV = ROOT / ".env.barc-token-plan"
TASK = "sb_021_halcyon_labs"
ARM = "v4"
DEST = Path("results/barc-token-plan-pilot")
USAGE_FIELDS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")


def provider(model):
    settings = dotenv_values(ENV, interpolate=False)
    names = {label: f"BARC_TOKEN_PLAN_{label.upper()}" for label in ("api_key", "base_url", "model")}
    values = {label: (settings.get(name) or "").strip() for label, name in names.items()}
    missing = [names[label] for label, value in values.items() if not value]
    if missing:
        raise ValueError("Fill " + ", ".join(missing) + " in " + ENV.name)
    base = values["base_url"].rstrip("/")
    url = urlsplit(base)
    if (url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment
            or any(char.isspace() for char in base) or url.path.endswith("/messages")):
        raise ValueError("Use an HTTPS Anthropic base URL without credentials or /messages")
    return {"api_key": values["api_key"], "base_url": base, "model": model,
            "upstream_model": values["model"]}


def summarize(records, attempted, labels):
    tokens = Counter()
    with_usage = with_cache = 0
    for row in records:
        usage = {key: row[key] for key in USAGE_FIELDS if type(row.get(key)) is int and row[key] >= 0}
        if "input_tokens" in usage and "output_tokens" in usage:
            tokens.update(usage)
            with_usage += 1
            with_cache += "cache_read_input_tokens" in usage
    return {
        "requests": attempted, "responses_with_token_usage": with_usage,
        "requests_without_complete_usage": max(0, attempted - with_usage),
        "responses_with_cache_hit_field": with_cache, "reported_tokens": dict(tokens),
        "returned_model_labels": sorted(labels),
    }


def usage_report(out, status, *, task=TASK, arm=ARM):
    actor_records, actor_labels = [], set()
    for path in sorted((out / "model_io").glob("*.response.raw")):
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size - 65536))
            if b"event: message_stop" not in stream.read():
                continue
        usage, labels = response_usage(path)
        actor_records.append(usage)
        actor_labels.update(labels)
    review_log = out / "evidence_review_events.jsonl"
    review_rows = []
    if review_log.is_file():
        review_rows = [item["event"] for item in holdout.read_events(review_log)
                       if item["event"].get("event") in {"review_response", "review_error"}]
    review_status = out / "evidence_review_status.json"
    review_attempted = (holdout.read_json(review_status)["review_requests_attempted"]
                        if review_status.is_file() else len(review_rows))
    return {
        "task": task, "arm": arm, "status": status["status"],
        "elapsed_seconds": status["elapsed_seconds"], "judge_calls": status["judge_calls"],
        "executor": summarize(actor_records, status["model_requests"], actor_labels),
        "reviewer": summarize([row.get("usage") or {} for row in review_rows], review_attempted,
                              {row["model"] for row in review_rows if row.get("model")}),
        "quota_source": "Compare the provider quota before and after the isolated task",
    }


def run(plan, base, sources, endpoint):
    out = ROOT / DEST / "tasks" / TASK
    row = next(row for row in plan["tasks"] if row["task"] == TASK)
    with holdout.SHARED_LOCK.open("r") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (out / "attempt.json").exists():
            raise ValueError(f"Pilot already attempted. Existing records are in {out}")
        holdout.prepare_native(sources)
        write_json(out / "model_provider.json", {
            "provider_host": urlsplit(endpoint["base_url"]).hostname,
            "requested_model": endpoint["upstream_model"], "executor_reasoning": base["reasoning_effort"],
            "reviewer_thinking": "disabled", "standalone_pilot": True,
        })
        status = holdout.run_one(plan, base, row, ARM, DEST, provider_endpoint=endpoint)
        write_json(out / "token_usage.json", usage_report(out, status))
        print(out / "token_usage.json", flush=True)
        return status["status"] == "completed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check-config", "run"))
    args = parser.parse_args()
    try:
        if args.mode == "check-config":
            base = holdout.read_json(holdout.campaign.CONFIG)
            endpoint = provider(base["model"])
            print("Configured host:", urlsplit(endpoint["base_url"]).hostname)
            print("Requested model:", endpoint["upstream_model"])
            return
        plan, base, sources = holdout.checked_plan()
        if not run(plan, base, sources, provider(base["model"])):
            raise SystemExit(1)
    except ValueError as exc:
        parser.exit(2, str(exc) + "\n")


if __name__ == "__main__":
    main()
