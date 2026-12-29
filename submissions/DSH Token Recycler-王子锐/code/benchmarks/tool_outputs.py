"""Offline paired evidence-retention benchmark; run from the repository root with -m.

External UTF-8 JSONL records require id, category, text, question, and facts. Optional
tool, command, path, pattern supply routing metadata. A fact is {"record": [strings]}
(same line), {"sequence": [strings]} (consecutive line fragments), or {"json": {field:
scalar, ...}} (all fields in a single object). Facts go to the scorer only.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
from time import perf_counter

from dsh_token_recycler.tokens import TokenCounter
from dsh_token_recycler.tool_output import compress_tool
from dsh_token_recycler.tool_output.routing import CATEGORIES


def fixture(category, index):
    """Generate varied, reproducible examples. Targets have known source positions."""
    family = index % 4
    rng = Random(2197 + CATEGORIES.index(category) * 127 + index)
    n = 3 if index in (0, 15) else rng.randrange(120, 185)
    pos = (0, n - 1, n // 2, rng.randrange(n))[family]
    key = f"worker{index:02d}"
    code = f"K{rng.randrange(1000, 9999)}"
    report = f"report-{index:02d}.txt"
    rows = [f"progress worker{j % 5} stage {j} background item={rng.randrange(10000)}" for j in range(n)]
    facts = [{"record": [key, code]}]
    question = f"Which record belongs to {key} and what value does it report?"
    metadata = {"tool": "bash"}

    if category == "search":
        command = "rg -n worker src"
        rows = [f"src/m{j % 6}.py:{j + 1}:worker cached lookup {j}" for j in range(n)]
        rows[pos] = f"src/handler.py:{pos + 1}:{key} returned {code}"
        if family == 1:  # Native DSH sections are also supported by the same route.
            metadata.update(tool="grep", path="src", pattern="worker")
            command = ""
            rows = [f"Found {n} matches", "", "src/search.py",
                    *(f"Line {j + 1}: " + (f"{key} returned {code}" if j == pos else f"worker cached lookup {j}")
                      for j in range(n))]
        elif family == 2:
            command = "rg --json worker src"
            rows = [json.dumps({"type": "match", "data": {"line_number": j + 1, "path": {"text": "src/search.py"},
                               "lines": {"text": (f"{key} returned {code}" if j == pos else f"worker cached lookup {j}")}}})
                    for j in range(n)]

    elif category == "directory":
        command = ("find cache -type f", "ls -1", "tree reports", "find cache -type f")[family]
        filename = f"{key}-{code}.csv"
        rows = [f"reports/batch{j // 12}/report-{j:04d}.csv" for j in range(n)]
        rows[pos] = f"reports/archive/{filename}"
        facts = [{"record": [filename]}]
        if family == 2:
            rows = ["reports", *(("└── " if j == n - 1 else "├── ") +
                    (filename if j == pos else f"report-{j:04d}.csv") for j in range(n)),
                    f"0 directories, {n} files"]
        if index == 19:
            rows = ["\0".join(rows)]  # Machine-facing find -print0 must pass through intact.
            command = "find reports -type f -print0"

    elif category == "log":
        command = "tail -n 500 service.log"
        rows = [f"2026-01-01T12:{j % 60:02d}:00 INFO {row}" for j, row in enumerate(rows)]
        level = ("ERROR", "WARN", "INFO", "FATAL")[family]
        span = f"span-{rng.randrange(10000, 99999)}"
        other_pos = (pos + max(1, n // 3)) % n
        rows[other_pos] = f"2026-01-01T12:44:00 INFO {key} assigned {span}"
        rows[pos] = f"2026-01-01T12:44:02 {level} {span} status={code}"
        facts = [{"record": [key, span]}, {"record": [span, code]}]
        question = f"Which span was assigned to {key}, and what was its final status?"
        if family == 3:
            metadata.update(tool="grep", path="service.log", pattern=".")
            command = ""
            rows = [f"Found {n} matches", "", "service.log", *(f"Line {j + 1}: {line}" for j, line in enumerate(rows))]

    elif category == "test":
        case = "test_" + key
        command = ("pytest -v", "npx jest", "cargo test", "go test -v")[family]
        if family == 0:
            rows = [f"checks/test_jobs.py::test_case_{j} PASSED" for j in range(n)]
            rows[pos:pos + 1] = ["================ FAILURES ================", f"_______ {case} _______",
                                 f"E   AssertionError: {code}"]
            rows.append(f"1 failed, {n - 1} passed in 2.1s")
            facts = [{"sequence": [case, code]}]
        elif family == 1:
            rows = [f"PASS src/jobs{j}.spec.js" for j in range(n)]
            rows[pos:pos + 1] = ["FAIL src/report.spec.js", f"  ● {case}", f"    Expected: {code}"]
            rows.append(f"Test Suites: 1 failed, {n - 1} passed")
            facts = [{"sequence": [case, code]}]
        elif family == 2:
            rows = [f"test jobs::case_{j} ... ok" for j in range(n)]
            rows[pos:pos + 1] = [f"---- {case} stdout ----", f"thread '{case}' panicked at src/jobs.rs:44: {code}"]
            rows.append(f"test result: FAILED. {n - 1} passed; 1 failed")
            facts = [{"record": [case, code]}]
        else:
            rows = [f"--- PASS: TestJob{j} (0.00s)" for j in range(n)]
            rows[pos:pos + 1] = [f"=== RUN   Test{key}", f"    jobs_test.go:41: {key} expected {code}",
                                 f"--- FAIL: Test{key} (0.00s)"]
            rows.append("FAIL example/jobs 0.053s")
        facts.append({"record": [rows[-1]]})
        question = f"What failed for {case} and what does the final test summary say?"

    elif category == "diff":
        command = "git diff"
        rows = []
        for j in range(n):
            fname = f"{key}.py" if j == pos else f"job{j}.py"
            rows.extend([f"--- a/{fname}", f"+++ b/{fname}", "@@ -1 +1 @@",
                         f"-previous_{j}", f"+token_{code}" if j == pos else f"+current_{j}"])
        facts = [{"sequence": [f"+++ b/{key}.py", "@@ -1 +1 @@", f"-previous_{pos}", f"+token_{code}"]}]
        if index == 19:
            rows[-3] = "@@ -1,5 +1,3 @@"  # Incomplete hunk, so the safe result is the original.

    elif category == "git":
        if family < 2:
            command = "git status --short"
            rows = [f"?? cache/pending-{j:04d}.tmp" for j in range(n)]
            status = "UU" if family == 0 else " M"
            rows[pos] = f"{status} notes/{key}-{code}.md"
            facts = [{"record": [status, f"notes/{key}-{code}.md"]}]
        else:
            command = "git log --oneline"
            rows = [f"{100000000 + j:09x} Update cache job {j}" for j in range(n)]
            rows[pos] = f"{100000000 + pos:09x} Publish {key} release {code}"
            facts = [{"record": [f"{100000000 + pos:09x}", key, code]}]

    elif category == "build":
        command = ("gcc -c jobs.c", "cargo check", "npx eslint src", "npm run build")[family]
        if family == 0:
            rows[pos] = f"{key}.c:35:2: error: unknown symbol {code}"
        elif family == 1:
            rows[pos:pos + 1] = [f"error[E0425]: missing symbol {code}", f"  --> src/{key}.rs:51:8"]
            facts = [{"sequence": [code, f"{key}.rs:51"]}]
        elif family == 2:
            rows[pos:pos + 1] = [f"/src/{key}.js", f"  34:2  warning  unchecked value {code}"]
            facts = [{"sequence": [f"{key}.js", code]}]
        else:
            rows[pos] = f"src/{key}.ts(34,2): error TS2304: missing {code}"

    elif category == "json":
        command = "curl -s api.invalid/jobs"
        items = [{"id": f"worker{j % 5}x", "status": "ready", "code": f"K{700 + j}", "attempt": j}
                 for j in range(n)]
        items[pos] = {"id": key, "status": ("ready" if family == 3 else "failed"), "code": code, "attempt": pos}
        facts = [{"json": {"id": key, "code": code}}, {"json": {"id": key, "attempt": pos}}]
        question = f"What code and attempt number does the record for {key} report?"
        if family == 0:
            rows = [json.dumps(items, indent=2)]
        elif family == 1:
            rows = [json.dumps({"region": "east", "data": {"jobs": items}})]
        elif family == 2:
            rows = [json.dumps(item) for item in items]
        else:
            rows = [json.dumps(items, separators=(",", ":"))]

    elif category == "terminal":
        command = "./report-progress"
        rows = [f"\x1b[32m{row}\x1b[0m" for row in rows]
        if family == 2:
            rows = [row + "\r" + row.replace("progress", "complete") for row in rows]
        level = ("begin", "completed", "WARNING", "ERROR")[family]
        rows[pos] = f"{level} {key} value={code}"

    elif category == "html":
        command = "curl -s https://site.invalid/reports"
        nav = "".join(f'<a href="/page/{j}">Daily report {j}</a>' for j in range(n))
        sentence = f"The recorded outcome for {key} was {code}."
        if family == 3:  # Navigation-only index should be returned intact.
            rows = [f"<html><body><nav>{nav}<a>{sentence}</a></nav></body></html>"]
        else:
            text = ("This report compares the recorded outcomes and timestamps from the regional checks. " * 5)
            rows = [f"<html><body><nav>{nav}</nav><article><h1>{report}</h1><p>{text}</p>",
                    f"<p>{sentence}</p></article></body></html>"]
    else:
        raise ValueError(f"unknown category {category}")
    return {"id": f"{category}-{index + 1:02d}", "category": category, "question": question,
            "text": "\n".join(rows), "command": command, **metadata, "facts": facts}


def synthetic_cases():
    return [fixture(category, i) for category in CATEGORIES for i in range(20)]


def _objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from _objects(child)


def _json_objects(text):
    try:
        return list(_objects(json.loads(text)))
    except ValueError:
        try:
            return [obj for line in text.splitlines() if line.strip() for obj in _objects(json.loads(line))]
        except ValueError:
            return []


@lru_cache(maxsize=1024)
def _literal(value):
    # Protect identifier and number boundaries: a retained E421 cannot prove E42.
    left = r"(?<!\w)" if re.match(r"\w", value[0]) else ""
    right = r"(?!\w)" if re.match(r"\w", value[-1]) else ""
    return re.compile(left + re.escape(value) + right)


def fact_scores(text, facts):
    """Check literal evidence ties before merging results across facts."""
    lines = text.splitlines()
    objects = None
    result = []
    for fact in facts:
        if not isinstance(fact, dict) or len(fact) != 1:
            raise ValueError("each fact needs one of record, sequence, json")
        kind, parts = next(iter(fact.items()))
        if kind in {"record", "sequence"}:
            if not isinstance(parts, list) or not parts or not all(isinstance(s, str) and s for s in parts):
                raise ValueError("record and sequence facts need a non-empty list of non-empty strings")
            patterns = [_literal(s) for s in parts]
            if kind == "record":
                ok = any(all(p.search(line) for p in patterns) for line in lines)
            else:
                ok = any(all(p.search(lines[i + j]) for j, p in enumerate(patterns))
                         for i in range(len(lines) - len(parts) + 1))
        elif kind == "json" and isinstance(parts, dict) and parts:
            if not all(isinstance(key, str) and key and not isinstance(val, (dict, list))
                       for key, val in parts.items()):
                raise ValueError("json facts need scalar fields")
            if objects is None:
                objects = _json_objects(text)
            ok = any(all(key in obj and type(obj[key]) is type(value) and obj[key] == value
                         for key, value in parts.items()) for obj in objects)
        else:
            raise ValueError("unknown or empty fact")
        result.append(ok)
    return result


def evaluate(cases, budget, counter, score_facts=fact_scores):
    seen = set()
    results = []
    for case in cases:
        case_id = case["id"]
        if not isinstance(case_id, str) or not case_id or case_id in seen:
            raise ValueError(f"missing or duplicate sample id: {case_id}")
        seen.add(case_id)
        if case["category"] not in CATEGORIES or not isinstance(case["facts"], list) or not case["facts"]:
            raise ValueError(f"{case_id}: unknown category or missing facts")
        raw = case["text"]
        off = score_facts(raw, case["facts"])
        if not all(off):
            raise ValueError(f"{case_id}: reference facts missing from raw input: {off}")
        start = perf_counter()
        receipt = compress_tool(raw, case["question"], budget, counter,
                                **{k: case[k] for k in ("tool", "command", "path", "pattern") if k in case})
        elapsed = perf_counter() - start
        view = receipt.pop("text")
        source = sha256(raw.encode("utf-8")).hexdigest()
        if (receipt["source_id"] != source or receipt["input_tokens"] != counter.text(raw)
                or receipt["output_tokens"] != counter.text(view)):
            raise ValueError(f"{case_id}: output receipt mismatch")
        results.append({"id": case_id, "expected_category": case["category"], **receipt, "elapsed_s": elapsed,
                        "facts": case["facts"], "off_retained": off, "on_retained": score_facts(view, case["facts"]),
                        "visible_text": view})
    if not results:
        raise ValueError("no samples")
    return results


def totals(rows):
    n = len(rows)
    off = sum(row["input_tokens"] for row in rows)
    on = sum(row["output_tokens"] for row in rows)
    changed = [r for r in rows if r["changed"]]
    facts = sum(len(r["facts"]) for r in rows)
    retained = sum(sum(r["on_retained"]) for r in rows)
    return {"samples": n, "facts": facts, "off_facts_retained": sum(sum(r["off_retained"]) for r in rows),
            "on_facts_retained": retained, "on_fact_retention": retained / facts,
            "complete_samples": sum(all(r["on_retained"]) for r in rows),
            "compressed_samples": len(changed), "complete_compressed_samples": sum(all(r["on_retained"]) for r in changed),
            "over_budget_outputs": sum(r["over_budget"] for r in rows),
            "category_matches": sum(r["expected_category"] == r["category"] for r in rows),
            "reasons": dict(Counter(r["reason"] for r in rows)), "off_visible_tokens": off,
            "on_visible_tokens": on, "token_reduction": (off - on) / off if off else None,
            "compression_seconds": sum(r["elapsed_s"] for r in rows)}


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, help="annotated external JSONL (default: controlled synthetic cases)")
    parser.add_argument("--budget", type=int, default=1024)
    parser.add_argument("--output-dir", type=Path, help="new directory for summary.json and audited results.jsonl")
    args = parser.parse_args(argv)
    if args.input:
        with args.input.open(encoding="utf-8") as handle:
            cases = [json.loads(s) for s in handle if s.strip()]
        corpus = "external"
    else:
        cases = synthetic_cases()
        corpus = "synthetic"
    results = evaluate(cases, args.budget, TokenCounter())
    summary = {"corpus": corpus, "budget": args.budget, "overall": totals(results), "categories": {}}
    for category in CATEGORIES:
        rows = [r for r in results if r["expected_category"] == category]
        if rows:
            summary["categories"][category] = totals(rows)
    summary_text = json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False)
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=False)
        (args.output_dir / "summary.json").write_text(summary_text + "\n", encoding="utf-8")
        with (args.output_dir / "results.jsonl").open("w", encoding="utf-8") as handle:
            for row in results:
                print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=handle)
    print(summary_text)


if __name__ == "__main__":
    run()
