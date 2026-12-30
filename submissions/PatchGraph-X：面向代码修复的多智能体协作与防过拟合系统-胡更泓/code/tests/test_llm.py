"""Local checks for the API protocol. None require a network connection."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmark.hardswe_bench40 import get_hardswe40_tasks
from experiments.llm import Client, request_body
from experiments.llm_audit import merge_method
from experiments.llm_eval import validate


class ModelExperimentTest(unittest.TestCase):
    def test_only_public_inputs(self):
        t = get_hardswe40_tasks()[0]
        t.update(holdout_tests="PRIVATE_HOLDOUT", ground_truth_funcs=["PRIVATE_ORACLE"])
        for arm in ("direct", "graph"):
            body = request_body(arm, t, t["files"], {"targets": []})
            self.assertNotIn("PRIVATE_", json.dumps(body))
            self.assertIn("test_public.py", body["messages"][1]["content"])

    def test_no_execution_outside_function(self):
        src = "def f(x): return x"
        self.assertTrue(validate(src, "def f(x): return x + 1", "f"))
        self.assertFalse(validate(src, "def f(x): return x + 1", "g"))
        self.assertFalse(validate(src, "import os\ndef f(x): return x"))
        self.assertFalse(validate(src, "def f(x): return open(x)"))
        self.assertFalse(validate(src, "def f(x): return x.__class__"))

    def test_merge_matching_method_only(self):
        src = "class C:\n    def get(self): return self._d\n"
        snippet = "    def get(self): return dict(self._d)\n"
        self.assertEqual(merge_method(src, "C.get", snippet), "class C:\n"+snippet)
        with self.assertRaises(ValueError):
            merge_method(src, "C.get", "def other(self): return 0")

    def test_missing_cache_never_calls_model(self):
        with tempfile.TemporaryDirectory() as d, patch("subprocess.run") as network:
            t = get_hardswe40_tasks()[0]
            with self.assertRaisesRegex(RuntimeError, "Missing replay"):
                Client(Path(d), None, 1).call(t, "direct", 1, t["files"])
            network.assert_not_called()
