"""Checks for deterministic paired scoring and experiment receipts."""
from collections import Counter
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from benchmarks.tool_outputs import evaluate, fact_scores, fixture, run, synthetic_cases, totals
from dsh_token_recycler.tokens import TokenCounter
from dsh_token_recycler.tool_output.routing import CATEGORIES


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counter = TokenCounter()

    def test_associations_cannot_cross_records(self):
        self.assertEqual(fact_scores("worker-A code=301\nworker-B code=402",
                                    [{"record": ["worker-A", "code=402"]},
                                     {"sequence": ["worker-A", "worker-B"]}]), [False, True])
        self.assertEqual(fact_scores("worker-A code=3012", [{"record": ["worker-A", "code=301"]}]), [False])
        raw = '{"items":[{"name":"a","code":301},{"name":"b","code":402}]}'
        self.assertEqual(fact_scores(raw, [{"json": {"name": "b", "code": 301}},
                                           {"json": {"name": "b", "code": 402}},
                                           {"json": {"name": "b", "code": "402"}}]), [False, True, False])
        self.assertEqual(fact_scores('{"name":"a","code":1}\n{"name":"b","code":2}',
                                    [{"json": {"name": "a", "code": 2}}]), [False])

    def test_cases_have_traceable_ground_truth_and_balance(self):
        cases = synthetic_cases()
        self.assertEqual(Counter(c["category"] for c in cases), {k: 20 for k in CATEGORIES})
        self.assertEqual(len(set(c["id"] for c in cases)), len(cases))
        for c in cases:
            self.assertTrue(all(fact_scores(c["text"], c["facts"])), c["id"])
        self.assertEqual(fixture("terminal", 6), fixture("terminal", 6))

    def test_missing_gold_and_duplicate_id_are_not_silently_scored(self):
        sample = fixture("search", 0)
        with self.assertRaisesRegex(ValueError, "reference facts"):
            evaluate([{**sample, "facts": [{"record": ["absent at source"]}]}], 1024, self.counter)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            evaluate([sample, sample], 1024, self.counter)

    def test_unchanged_and_over_budget_cases_count(self):
        small = fixture("search", 0)
        unsafe = fixture("directory", 19)
        rows = evaluate([small, unsafe, fixture("test", 3)], 512, self.counter)
        summary = totals(rows)
        self.assertEqual(summary["samples"], 3)
        self.assertEqual(summary["category_matches"], 3)
        self.assertEqual(summary["reasons"]["within_budget"], 1)
        self.assertEqual(summary["reasons"]["protected_output"], 1)
        self.assertEqual(summary["over_budget_outputs"], 1)
        self.assertEqual(summary["off_visible_tokens"], sum(self.counter.text(c["text"])
                             for c in (small, unsafe, fixture("test", 3))))
        self.assertEqual(summary["on_visible_tokens"], sum(self.counter.text(r["visible_text"]) for r in rows))
        self.assertEqual(summary["off_facts_retained"], summary["facts"])

    def test_external_jsonl_and_saved_report(self):
        with tempfile.TemporaryDirectory() as root:
            input_file = Path(root, "corpus.jsonl")
            output = Path(root, "out")
            input_file.write_text(json.dumps(fixture("build", 1)) + "\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                run(["--input", str(input_file), "--output-dir", str(output), "--budget", "150"])
            summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
            row = json.loads((output / "results.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(summary["corpus"], "external")
            self.assertEqual(summary["overall"]["samples"], 1)
            self.assertEqual(row["category"], "build")
            self.assertEqual(row["on_retained"], [True])


if __name__ == "__main__":
    unittest.main()
