"""Generate and score the 1,000-case suite with the local compression engine."""
import argparse
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path
import re

from benchmarks.course.tool_cases import FAMILIES, GROUPS, SEED, case, dumps
from benchmarks.tool_outputs import evaluate, fact_scores, totals
from dsh_token_recycler.tokens import TokenCounter


def selected_change(view, spec):
    """The target change must occur in a hunk for the specified source file."""
    old_file = new_file = None
    in_hunk = False
    for line in view.splitlines():
        if line.startswith("diff --git "):
            old_file = new_file = None
            in_hunk = False
        elif line.startswith("--- "):
            old_file = line.removeprefix("--- a/")
            new_file = None
            in_hunk = False
        elif line.startswith("+++ "):
            new_file = line.removeprefix("+++ b/")
            in_hunk = False
        elif line.startswith("@@ "):
            in_hunk = True
        elif in_hunk and old_file == new_file == spec["path"] and line == spec["change"]:
            return True
    return False


def score(view, facts):
    # SGR colours do not change the visible boundaries of words.
    text = re.sub(r"\x1b\[[0-9;]*m", "", view)
    return [selected_change(text, f["diff"]) if "diff" in f else fact_scores(text, [f])[0]
            for f in facts]


def save_lines(path, rows):
    digest = sha256()
    with path.open("xb") as stream:
        for row in rows:
            data = (dumps(row) + "\n").encode("utf-8")
            digest.update(data)
            stream.write(data)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path, help="a new directory")
    out = parser.parse_args().output_dir
    inputs, keys = [], []
    for category in GROUPS:
        for layout in range(100):
            sample, key = case(category, layout)
            inputs.append(sample)
            keys.append(key)
    if len({x["text"] for x in inputs}) != 1000:
        raise ValueError("Expected 1,000 different inputs")
    for sample, key in zip(inputs, keys):
        if key["answer"] in sample["question"]:
            raise ValueError(f"{sample['id']}: answer appears in the question")
        removed = sample["text"].replace(key["answer"], "REMOVEDANSWER")
        if all(score(removed, key["facts"])):
            raise ValueError(f"{sample['id']}: removing the answer did not invalidate the evidence")
    out.mkdir(exist_ok=False, parents=True)
    source_hash = save_lines(out / "cases.jsonl", inputs)
    gold_hash = save_lines(out / "gold.jsonl", keys)
    samples = ({**sample, "facts": key["facts"]} for sample, key in zip(inputs, keys))
    rows = evaluate(samples, 1024, TokenCounter(), score_facts=score)
    groups = {}
    for sample, result in zip(inputs, rows):
        result["family"] = sample["family"]
        groups.setdefault((sample["category"], sample["family"]), []).append(result)
    save_lines(out / "results.jsonl", rows)
    summary = {
        "engine": metadata.version("dsh-token-recycler"),
        "tokenizers": metadata.version("tokenizers"),
        "budget": 1024, "seed": SEED, "cases": len(rows),
        "source_sha256": source_hash, "gold_sha256": gold_hash,
        "overall": totals(rows),
        "categories": {k: totals([r for r in rows if r["expected_category"] == k]) for k in GROUPS},
        "families": {f"{k}/{f}": totals(groups[k, f]) for k in GROUPS for f in FAMILIES[k]},
        "incomplete_ids": [r["id"] for r in rows if not all(r["on_retained"])],
        "routing_mismatches": [r["id"] for r in rows if r["expected_category"] != r["category"]],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary["overall"], indent=2))


if __name__ == "__main__":
    main()
