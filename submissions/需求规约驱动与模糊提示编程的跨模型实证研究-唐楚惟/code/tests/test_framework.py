"""Unit tests for Spec-or-Vibe Benchmark Harness (including audit regression tests)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from spec_vibe_bench.api_client import extract_json_object, extract_python_code
from spec_vibe_bench.evaluators import (
    _classify_failures,
    _outputs_match,
    calculate_ora,
    calculate_tkqr,
    eval_livecodebench,
    eval_orchid_bcb,
    get_excluded_case_indices,
)
from spec_vibe_bench.models import Usage
from spec_vibe_bench.runner import _exact_case_metrics, _exact_mcnemar_p, summarize_traces
from spec_vibe_bench.schemas.validator import validate_spec_contract


class TestSpecVibeFramework(unittest.TestCase):
    def test_extract_helpers(self) -> None:
        raw = "Here is output:\n```python\ndef f(x):\n    return x + 1\n```\n"
        self.assertEqual(extract_python_code(raw), "def f(x):\n    return x + 1")

        py3 = "```python3\ndef h(x):\n    return x\n```"
        self.assertEqual(extract_python_code(py3), "def h(x):\n    return x")

        unclosed = "```python\ndef g(x):\n    return x * 2\n"
        self.assertEqual(extract_python_code(unclosed), "def g(x):\n    return x * 2")

        raw_json = "Sure:\n```json\n{\"a\": 1, \"b\": \"ok\"}\n```"
        self.assertEqual(extract_json_object(raw_json), {"a": 1, "b": "ok"})

    def test_usage_reasoning_tokens_add(self) -> None:
        u1 = Usage(prompt_tokens=10, completion_tokens=20, total_tokens=30, reasoning_tokens=12, cost_usd=0.001)
        u2 = Usage(prompt_tokens=5, completion_tokens=15, total_tokens=20, reasoning_tokens=8, cost_usd=0.002)
        u1.add(u2)
        self.assertEqual(u1.reasoning_tokens, 20)
        self.assertEqual(u1.total_tokens, 50)
        self.assertAlmostEqual(u1.cost_usd, 0.003, places=6)

    def test_float_tolerance_and_strict_int(self) -> None:
        self.assertTrue(_outputs_match("0.3333333333\n", "0.333333333333333\n", float_tol=1e-8))
        self.assertTrue(_outputs_match("1.00000000e-05", "0.00001000000001", float_tol=1e-8))
        self.assertFalse(_outputs_match("0.3333", "0.3334", float_tol=1e-8))
        self.assertFalse(_outputs_match("100", "101", float_tol=1e-8))

    def test_excluded_invalid_cases(self) -> None:
        self.assertEqual(get_excluded_case_indices("clarify__task_78_abc392_f"), {17, 26})
        self.assertEqual(get_excluded_case_indices("clarify__task_69_abc392_b"), set())
        code = "print(int(input()) + 1)\n"
        cases = [{"input": "1\n", "output": "2\n"}, {"input": "bad\n", "output": "0\n"}]
        res = eval_livecodebench(code, cases, excluded_case_indices={2})
        self.assertTrue(res.task_passed)
        self.assertEqual((res.passed_tests, res.total_tests), (1, 1))
        self.assertEqual(res.case_results, [{"id": "case_1", "passed": True}])

    def test_exact_set_intersection_prevents_false_recovery(self) -> None:
        # Clear passes case_1 only; Vibe passes none; Spec passes case_2 only.
        # Scalar diff would falsely claim 1 recovered; exact intersection must be 0.
        v_cases = [{"id": "c1", "passed": False}, {"id": "c2", "passed": False}]
        s_cases = [{"id": "c1", "passed": False}, {"id": "c2", "passed": True}]
        c_cases = [{"id": "c1", "passed": True}, {"id": "c2", "passed": False}]
        amb_def, spec_rec, new_p, reg_f, net_d, exact = _exact_case_metrics(
            v_cases, s_cases, c_cases, 0, 1, 1
        )
        self.assertTrue(exact)
        self.assertEqual((amb_def, spec_rec, new_p, reg_f, net_d), (1, 0, 1, 0, 1))

    def test_exact_mcnemar(self) -> None:
        self.assertAlmostEqual(_exact_mcnemar_p(5, 0), 0.0625, places=6)
        self.assertAlmostEqual(_exact_mcnemar_p(4, 0), 0.125, places=6)
        self.assertAlmostEqual(_exact_mcnemar_p(3, 3), 1.0, places=6)

    def test_multimodel_summarize_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for model, spec_pass in [("model-a", True), ("model-b", False)]:
                mdir = root / "experiments" / "traces" / model
                mdir.mkdir(parents=True, exist_ok=True)
                for arm, passed in [
                    ("vibe_coding", False),
                    ("spec_driven", spec_pass),
                    ("oracle_clear_spec", True),
                ]:
                    tr = {
                        "task_key": "clarify__task_1",
                        "benchmark": "ClarifyCodeBench+LiveCodeBench",
                        "benchmark_task_id": "t1",
                        "ambiguity_type": "Terminology",
                        "arm": arm,
                        "model": model,
                        "oracle_model": "claude-haiku-5.5" if arm == "spec_driven" else None,
                        "evaluation": {
                            "task_passed": passed,
                            "passed_tests": 10 if passed else 2,
                            "total_tests": 10,
                            "pass_rate": 1.0 if passed else 0.2,
                            "failure_category": "Passed" if passed else "WrongAnswer",
                        },
                        "agent_usage": {"total_tokens": 100, "reasoning_tokens": 25, "cost_usd": 0.0},
                        "oracle_usage": {"total_tokens": 20 if arm == "spec_driven" else 0, "cost_usd": 0.0},
                        "total_usage": {"total_tokens": 120 if arm == "spec_driven" else 100, "reasoning_tokens": 25, "cost_usd": 0.0},
                        "wall_clock_sec": 1.5,
                        "spec_valid": True if arm == "spec_driven" else None,
                        "clarification_qa": [{"question": "q", "answer": "a"}] if arm == "spec_driven" else [],
                        "clarification_metrics": {"tkqr": 0.8, "ora": 1.0} if arm == "spec_driven" else None,
                    }
                    (mdir / f"clarify__task_1__{arm}.json").write_text(json.dumps(tr), encoding="utf-8")
            summary = summarize_traces(root)
            self.assertEqual(summary["total_runs"], 6)
            self.assertEqual(summary["paired_tasks_count"], 2)
            self.assertEqual(summary["models"], ["model-a", "model-b"])
            self.assertEqual(summary["by_model_summary"]["model-a"]["spec_recovered_regressions"], 1)
            self.assertEqual(summary["by_model_summary"]["model-b"]["spec_recovered_regressions"], 0)
            self.assertIn("statistical_tests", summary)

    def test_spec_contract_validation(self) -> None:
        valid = {
            "task_id": "orchid__BigCodeBench_0",
            "summary": "Compute average sum of abs differences across shuffled permutations.",
            "interface_contract": "task_func(numbers=list(range(1, 3))) -> float",
            "responsibilities": ["Iterate permutations", "Shuffle each copy", "Compute mean sum of diffs"],
            "preconditions": ["numbers is a sequence of numbers"],
            "postconditions": ["Returns float >= 0.0"],
            "invariants": ["Input list is not mutated"],
            "edge_cases": ["Empty or 1-element list returns 0.0"],
            "error_handling": [],
            "acceptance_criteria": [
                {"id": "AC1", "description": "Default input", "expected_behavior": "Returns positive float"}
            ],
        }
        ok, errs = validate_spec_contract(valid)
        self.assertTrue(ok, f"Unexpected errors: {errs}")

        invalid = {"task_id": "x"}
        ok2, errs2 = validate_spec_contract(invalid)
        self.assertFalse(ok2)
        self.assertGreaterEqual(len(errs2), 5)

    def test_orchid_evaluator_and_classification(self) -> None:
        sol = "def add(a, b):\n    return a + b\nif __name__ == '__main__':\n    print('hi')\n"
        tests = (
            "import unittest\n"
            "class T(unittest.TestCase):\n"
            "    def test_ok(self): self.assertEqual(add(2, 3), 5)\n"
            "    def test_neg(self): self.assertEqual(add(-1, 1), 0)\n"
        )
        res = eval_orchid_bcb(sol, tests)
        self.assertTrue(res.task_passed)
        self.assertEqual((res.passed_tests, res.total_tests), (2, 2))
        self.assertEqual(len(res.case_results), 2)

        # Ensure AssertionError mentioning ValueError is not misclassified as RuntimeError:ValueError
        self.assertEqual(
            _classify_failures(["FAIL test_x: AssertionError: ValueError not raised"]),
            "AssertionMismatch",
        )
        self.assertEqual(
            _classify_failures(["ERR test_x: ValueError: bad input"]),
            "RuntimeError:ValueError",
        )

    def test_livecodebench_evaluator(self) -> None:
        code = "a, b = map(int, input().split())\nprint(a + b)\n"
        cases = [{"input": "2 3\n", "output": "5\n"}, {"input": "10 -4\n", "output": "6\n"}]
        res = eval_livecodebench(code, cases)
        self.assertTrue(res.task_passed)
        self.assertEqual((res.passed_tests, res.total_tests), (2, 2))

    def test_clarify_metrics(self) -> None:
        self.assertAlmostEqual(calculate_tkqr([1, 1, 0], 2), 1.0, places=5)
        self.assertAlmostEqual(calculate_tkqr([0, 1, 0], 1), 0.63093, places=4)
        self.assertAlmostEqual(calculate_ora(2, 2), 1.0, places=5)
        self.assertAlmostEqual(calculate_ora(3, 2), 0.5, places=2)


if __name__ == "__main__":
    unittest.main()
