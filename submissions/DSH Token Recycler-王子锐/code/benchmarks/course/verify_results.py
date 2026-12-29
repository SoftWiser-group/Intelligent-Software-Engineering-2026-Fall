"""Reconcile the published figures with the submitted tables, without model calls."""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "artifacts"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(name):
    with (ART / name).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def reading(data):
    ids = read(ROOT / "code/benchmarks/longbench-200.json")["ids"]
    check("reading items", len(ids), data["items"])
    check("unique reading items", len(set(ids)), 200)
    with (ART / "reading/paired-counts.csv").open(encoding="utf-8", newline="") as stream:
        counts = list(csv.DictReader(stream))
    check("paired total", sum(int(x["question_count"]) for x in counts), len(ids))
    for arm in ("full", "elastic_4k"):
        score = sum(int(x["question_count"]) for x in counts if x[arm + "_result"] == "correct")
        row = data[arm]
        check(arm, score, row["correct"])
        check(arm, row["input"] + row["output"], row["total"])
        print(f"Reading {arm} (aggregate): {score}/{len(ids)}, {row['total']:,} tokens")


def tools(data):
    cases = records("tools/tool-scores.jsonl")
    usage = records("tools/tool-usage.jsonl")
    local = read(ART / "tools/retention.json")["overall"]
    check("unique tool items", len(set(x["id"] for x in cases)), 1000)
    check("tool items", len(cases), 1000)
    check("tool batches", len(usage), 468)
    check("complete samples", sum(x["complete_evidence"] for x in cases), local["complete_samples"])
    for key, value in data["local"].items():
        check(key, local[key], value)
    labels = {(True, True): "both_correct", (False, False): "both_wrong",
              (True, False): "regressed", (False, True): "improved"}
    changes = Counter(labels[x["raw"]["correct"], x["compressed"]["correct"]] for x in cases)
    check("tool transitions", dict(changes), data["transitions"])
    for arm in ("raw", "compressed"):
        batches = [b for b in usage if b["arm"] == arm]
        check(arm + " batches", len({b["batch"] for b in batches}), len(batches))
        check(arm + " sample assignments",
              Counter((b["category"], b["batch"], i) for b in batches for i in b["ids"]),
              Counter((x["category"], x[arm]["batch"], x["id"]) for x in cases))
        for b in batches:
            check("batch tokens", b["input"] + b["output"], b["total"])
        for x in cases:
            a = x[arm]
            check(x["id"], a["valid_batch_format"] and a["answer"] == x["gold"], a["correct"])
        for category, pair in {**data["categories"], "all": data["all"]}.items():
            rows = [x for x in cases if category in ("all", x["category"])]
            calls = [b for b in batches if category in ("all", b["category"])]
            measured = {"correct": sum(x[arm]["correct"] for x in rows),
                        "items": len(rows), "requests": len(calls)}
            for key in ("input", "output", "total"):
                measured[key] = sum(b[key] for b in calls)
            for key, value in measured.items():
                check(f"{category}/{arm}/{key}", value, pair[arm][key])
        overall = data["all"][arm]
        print(f"Tools {arm}: {overall['correct']}/{len(cases)}, {overall['total']:,} tokens")
    print(f"Facts retained: {local['on_facts_retained']}/{local['facts']}, {dict(changes)}")


def evidence(replay, live):
    rows = records("evidence/workflows.jsonl")
    audit = read(ART / "evidence/independent-audit.json")
    check("workflow records", len(rows), 300)
    totals = {}
    for arm, summary in replay["arms"].items():
        subset = [r for r in rows if r["arm"] == arm]
        check(arm + " records", len(subset), 100)
        totals[arm] = {r["id"]: r["metrics"]["serializedRequestTokens"] for r in subset}
        check(arm + " distinct workflows", len(totals[arm]), 100)
        for source in (audit["totals"][arm], summary):
            for key, value in source.items():
                check(f"{arm}/{key}", sum(x["metrics"][key] for x in subset), value)
        print(f"Replay {arm}: {sum(totals[arm].values()):,} local tokens")
    for arm in ("read_only", "cross_tool"):
        check("paired workflows", set(totals[arm]), set(totals["baseline"]))
    savings = [v - totals["cross_tool"][k] for k, v in totals["baseline"].items()]
    for key, value in (("fullRequestSaved", sum(savings)), ("workflowsSaving", sum(x > 0 for x in savings)),
                       ("workflowsCosting", sum(x < 0 for x in savings))):
        check(key, value, replay["cross_vs_off"][key])
    cases = read(ART / "evidence/live-summary.json")["cases"]
    check("live cases", len(cases), 4)
    for arm, summary in live["arms"].items():
        for key, value in summary.items():
            check(f"live {arm}/{key}", sum(x[arm]["measures"][key] for x in cases.values()), value)
        print(f"Live {arm}: {summary['correctFinal']}/{len(cases)}, {summary['total']:,} tokens")


if __name__ == "__main__":
    summary = read(ART / "summary.json")
    reading(summary["reading"])
    tools(summary["tool_outputs"])
    evidence(summary["evidence_replay"], summary["evidence_live"])
    print("OK")
