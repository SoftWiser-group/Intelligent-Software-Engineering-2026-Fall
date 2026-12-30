"""Regression tests with tiny in-memory repos, no network or model calls."""
import copy
from collections import Counter
from pathlib import Path
import unittest

from benchmark.hardswe_bench40 import get_hardswe40_tasks
from experiments.run import metrics
from src.orchestrator import build_systems, same_suite
from src.sandbox import RepoSandbox, TestRunResult
from src.sbfl_cd import compute_sbfl_spectra
from src.test_synth_v4 import SemanticPreservingTestSynth


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tasks = {t["task_id"]: t for t in get_hardswe40_tasks()}
        self.systems = build_systems()

    def sandbox(self, task_id):
        repo = RepoSandbox(self.tasks[task_id]["files"])
        self.addCleanup(repo.cleanup)
        return repo

    def test_matrix(self):
        self.assertEqual(len({s.system_name for s in self.systems}), 7)
        self.assertIsInstance(self.systems[-1].test_synth, SemanticPreservingTestSynth)
        self.assertEqual(Counter(t["dimension"] for t in self.tasks.values()),
                         dict(CallChain=12, OverfitTrap=12, MultiHunk=8, StandardMultiFile=8))
        self.assertTrue(all("holdout_eval.py" not in t["files"] for t in self.tasks.values()))

    def test_depth_breaks_spectrum_tie(self):
        repo = self.sandbox("HSB-01")
        def peaks(weighted):
            scores = compute_sbfl_spectra(repo.temp_dir, weighted)
            return [max(v for (file, _), v in scores.items() if file == name)
                    for name in ("api.py", "service.py", "engine.py")]
        self.assertEqual(peaks(False), [1, 1, 1])
        a, b, c = peaks(True)
        self.assertLess(a, b)
        self.assertLess(b, c)

    def test_equal_length_edit_and_restore(self):
        repo = self.sandbox("HSB-14")
        compute_sbfl_spectra(repo.temp_dir)
        self.assertFalse(repo.run_tests().passed)
        src = repo.current_files["core.py"]
        repo.apply_patch("core.py", src.replace(" and ", " or  "))
        self.assertTrue(repo.run_tests().passed)
        repo.restore_file("core.py")
        self.assertFalse(repo.run_tests().passed)
        self.assertFalse(list(Path(repo.temp_dir).rglob("*.pyc")))

    def test_bad_runs_cannot_be_checkpoints(self):
        orig = TestRunResult(False, 2, set(), {"a", "b"})
        self.assertFalse(same_suite(orig, TestRunResult(False, 0, error_types=["TimeoutError"])))
        self.assertFalse(same_suite(orig, TestRunResult(False, 1, set(), {"import_error"})))
        self.assertTrue(same_suite(orig, TestRunResult(False, 2, {"b"}, {"a"})))

    def test_path_guard(self):
        repo = self.sandbox("HSB-13")
        with self.assertRaises(ValueError):
            repo.apply_patch("../out.py", "")

    def test_probe_types(self):
        probes = self.systems[-1].test_synth._synthesize_probes
        self.assertIsInstance(probes("def f(items): return items", "f")[0][0], list)
        self.assertIn([49], probes("def f(cost): return cost > 50", "f"))

    def test_sparse_boundary_ranking(self):
        t = self.tasks["HSB-13"]
        greedy = self.systems[4].solve(t)
        semantic = self.systems[-1].solve(t)
        self.assertTrue(greedy.overfitted)
        self.assertTrue(semantic.true_fix)
        self.assertIn("+    return len(pwd) >= min_len", semantic.selected_diff)
        self.assertEqual(metrics([greedy, semantic])["overfit_rate"], 0.5)

    def test_holdout_does_not_select_patch(self):
        t = copy.deepcopy(self.tasks["HSB-13"])
        original = self.systems[-1].solve(t)
        t["holdout_tests"] = ("import unittest\nclass H(unittest.TestCase):\n"
                              "    def test_reject(self): self.fail('sentinel')\n")
        changed = self.systems[-1].solve(t)
        self.assertTrue(original.true_fix)
        self.assertTrue(changed.overfitted)
        self.assertEqual(original.selected_diff, changed.selected_diff)

    def test_two_files(self):
        result = self.systems[-1].solve(self.tasks["HSB-26"])
        self.assertEqual(result.checkpoints_committed, 1)
        self.assertTrue(result.true_fix)
        self.assertIn("+++ b/mod_a.py", result.selected_diff)
        self.assertIn("+++ b/mod_b.py", result.selected_diff)


if __name__ == "__main__":
    unittest.main()
