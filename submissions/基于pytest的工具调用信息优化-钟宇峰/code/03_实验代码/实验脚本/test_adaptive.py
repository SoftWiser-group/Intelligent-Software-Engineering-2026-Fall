import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from obsview.render import ObsState, Renderer, RenderConfig
from obsview.model import ObsViewModel
from obsview.evidence import size

LOG = """F [100%]
==== FAILURES ====
_____ test_example _____
>   assert 2 == 3
E   assert 2 == 3
test_demo.py:8: AssertionError
===== short test summary info =====
FAILED test_demo.py::test_example - assert 2 == 3
1 failed in 0.1s
"""
ZERO = "\n----------------------------------------------------------------------\nRan 0 tests in 0.000s\n\nNO TESTS RAN\n"


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.r = Renderer(RenderConfig(mode="indexed"), d.name)
        self.s = ObsState()

    def show(self, raw, cmd="run-all", rc=1, exc=""):
        self.s.step += 1
        text = self.r.render(cmd, dict(output=raw, returncode=rc, exception_info=exc), self.s)
        stat = self.s.stats[-1]
        self.assertEqual(stat["view_tokens"], size(text))
        self.assertLessEqual(size(text), self.r.config.budget)
        return text, stat

    def test_wrapper_and_short(self):
        a, b = self.show(LOG)
        self.assertEqual(b['reason'], 'pytest')
        self.assertIn(LOG, a)
        self.assertFalse(b['compressed'])
        a, b = self.show(LOG)
        self.assertIn("step 1", a)
        self.assertTrue(b["reminder"])

    def test_long(self):
        s = LOG.replace(">   ", "noise\n"*600+">   ")
        a, b = self.show(s)
        self.assertTrue(b['compressed'])
        for token in ("test_demo.py::test_example", "test_demo.py:8", "assert 2 == 3"):
            self.assertIn(token, a)
        self.assertEqual(self.show(s)[1]["kind"], "dedup")
        self.assertEqual(next(Path(self.r.root).rglob("*.log")).read_text(), s)

    def test_chain(self):
        s = LOG.replace(">   ", "noise\n"*600+"E   KeyError: missing\nDuring handling of the above exception, another exception occurred:\n>   ")
        a, b = self.show(s)
        self.assertEqual(b["kind"], "excerpts")
        self.assertIn("KeyError: missing", a)
        self.assertIn("assert 2 == 3", a)

    def test_independent_keys(self):
        for raw, cmd, rc, e in [("X","a",1,""),("X","b",1,""),("X","a",0,""),
                                ("Y","a",1,""),("X","a",1,"timeout")]:
            self.assertNotEqual(self.show(raw, cmd, rc, e)[1]["kind"], "dedup")
        _, st = self.show("X", "a")
        self.assertEqual(st["kind"], "dedup")
        self.assertFalse(st["reminder"])

    def test_silent(self):
        self.show("", rc=0)
        a, b = self.show("", rc=0)
        self.assertIn("same output", a)
        self.assertNotIn("unchanged", a)

    def test_unit(self):
        self.assertEqual(self.show(ZERO, rc=5)[1]['kind'], "zero_tests")
        self.assertIn('prior', self.show("prior\n"+ZERO)[0])
        fail = "F\nFAIL: test_x\nRan 1 test in 0.020s\n\nFAILED (failures=1)\n"
        self.assertEqual(self.show(fail)[1]["reason"], "unittest")

    def test_trace(self):
        tb = 'Traceback (most recent call last):\n  File "x.py", line 4, in foo\n    fn()\nValueError: bad\n'
        self.assertEqual(self.show(tb)[1]["reason"], "traceback")
        self.assertFalse(self.show(tb, "cat examples", 0)[1]["routed"])
        self.assertEqual(self.show("error: unknown flag", rc=2)[1]["reason"], "command_error")
        self.assertEqual(self.show("error: unknown flag", rc=0)[1]["reason"], "fallback")

    def test_disable_dedup(self):
        self.r.config.dedup = False
        self.assertEqual(self.show(LOG), self.show(LOG))

    def test_budget(self):
        self.r.config.budget = 9
        self.show(LOG)
        self.show(LOG)
        self.show("x " * 900)
        self.show(ZERO)

    def test_short_pipeline_unknown_status(self):
        view, stat = self.show(LOG, "pytest | tail -50", rc=0)
        self.assertIn("pytest rc unknown", view)
        self.assertTrue(view.endswith(LOG))
        self.assertFalse(stat["compressed"])

    def test_successful_log_reader(self):
        raw = LOG.replace(">   ", "detail\n"*600 + ">   ")
        text, stat = self.show(raw, "cat output.log", 0)
        self.assertTrue(stat["compressed"])
        self.assertEqual(stat["reason"], "pytest_report")
        self.assertIn("rc=0 (reader)", text)
        self.assertIn("test_demo.py:8", text)
        for bad in [raw+raw, raw+"extra", raw[9:], raw.replace("1 failed","2 failed")]:
            self.assertFalse(self.show(bad, "cat log", 0)[1]["routed"])
        self.assertFalse(self.show(raw, "pytest -q", 0)[1]["routed"])

    def test_index(self):
        from obsview.adaptive import function_index
        text = "2 failed\nFAILED a.py::Suite::test_one[x]\na.py:3\nE x\nFAILED b.py::test_two\nb.py:8\nE y"
        view = function_index(text, 1200)
        self.assertIn("1. test_one\n2. test_two", view)
        self.assertIn("FAILED a.py::Suite::test_one[x]", view)
        self.assertEqual(function_index(text, size(text)), text)
        self.assertEqual(function_index(LOG, 1200), LOG)

    def test_active_configuration(self):
        import yaml
        from minisweagent.models import get_model
        from minisweagent.environments import get_environment
        from obsview.environment import ObsViewLocalEnvironment
        cfg = yaml.safe_load((Path(__file__).resolve().parents[1]/"obsview.yaml").read_text())
        self.assertEqual(get_model("local-test", cfg["model"]).renderer.config.mode, "indexed")
        self.assertEqual(ObsViewModel(model_name="local-test").renderer.config.mode, "indexed")
        self.assertIsInstance(get_environment(cfg["environment"]), ObsViewLocalEnvironment)

    def test_capture(self):
        m = ObsViewModel(root=self.r.root, model_name="local-test", obs_mode="indexed")
        cmd = 'pytest | tail -1'
        o = dict(output=LOG.splitlines()[-1], returncode=0,
                 extra=dict(pytest_capture=dict(command='pytest',output=LOG,returncode=1,truncated=True)))
        def show():
            return m.format_observation_messages(dict(extra=dict(actions=[dict(command=cmd)])), [o])[0]
        first = show()
        self.assertIn("test_demo.py:8", first["content"])
        self.assertTrue(first["extra"]["obs_routing"]["used_full"])
        self.assertEqual(show()["extra"]["obs_routing"]["kind"], "dedup")
        o["extra"]["pytest_capture"]["output"] = LOG.replace("test_demo.py:8","test_demo.py:9")
        self.assertIn("test_demo.py:9", show()["content"])
