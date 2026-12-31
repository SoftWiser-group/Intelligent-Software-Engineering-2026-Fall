"""Test code generation, verification, and scoring."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codegen import driver, matches
from contracts import parse_plain_contract
from evaluate import DATA, IDS, complete, load, prompt, summarize, trials
from restore import MANUAL_IDS
from verification import (
    check,
    invoke,
    procedures,
    proof_program,
    replay,
    spec_program,
    translate,
)


def toy():
    spec = parse_plain_contract(
        "Entry function: inc\nRequires:\n  in_x >= 0\nEnsures:\n  result == in_x + 1\n"
    )
    task = {
        "entry": "inc",
        "signature": "int inc(int x)",
        "problem": "Increment a nonnegative number.",
        "code": "int inc(int x){return x+1;}",
        "spec": spec,
    }
    task["template"] = translate(task, {})
    return task


class ProjectTests(unittest.TestCase):
    def test_data_and_interfaces(self):
        self.assertEqual(len(IDS), 100)
        self.assertEqual(len(MANUAL_IDS), 30)
        for name in IDS:
            task = load(name)
            self.assertTrue(task["cases"])
            self.assertIn(task["entry"], procedures(task["template"]))
            self.assertEqual(task["template"], proof_program(task, {}))
            self.assertNotIn("free invariant", task["template"])
            if name in MANUAL_IDS:
                self.assertTrue(
                    json.loads((DATA / name / "manual.json").read_text())["proof"]
                )
            for mode in ("code", "spec", "proof"):
                question = prompt(task, mode)
                self.assertIn(task["signature"], question)
                self.assertEqual(task["code"] in question, mode == "proof")
            if len(procedures(task["template"])) == 1:
                self.assertIn("assertions", prompt(task, "proof"))
            self.assertIn(
                "procedure " + task["entry"] + "(",
                (DATA / name / "answer.bpl").read_text(),
            )
            self.assertTrue(
                driver(task)[1] or all(answer == [] for _, answer in task["cases"])
            )

    def test_special_interfaces(self):
        self.assertIn('char a0[] = "aba";', driver(load("lc242"))[0])
        self.assertIn("NULL, 0, NULL", driver(load("lc598"))[0])
        self.assertIn("memcmp(original", driver(load("lc303"))[0])
        task = load("lc448")
        self.assertTrue(matches(task, "2 4 1 3", driver(task)[1]))
        self.assertFalse(matches(task, "4 2 1 3", driver(task)[1]))
        self.assertFalse(matches(task, "2 4 4 3", driver(task)[1]))
        self.assertIn("n > 0 && !out", driver(load("lc728"))[0])

    def test_input_separation(self):
        task = toy()
        for mode in ["code", "spec"]:
            text = prompt(task, mode)
            self.assertNotIn(task["code"], text)
            self.assertNotIn(task["spec"].ensures[0], text)
        self.assertIn(task["code"], prompt(task, "proof"))
        self.assertEqual(prompt(task, "repair"), prompt(task, "proof"))

    def test_fixed_contract(self):
        task = load("lc69")
        for candidate in [
            {"global": ["axiom false;"]},
            {"mySqrt": {}},
            {"loop_0": {"invariants": ["true; assume false"]}},
            {"loop_0": {"requires": ["true //"]}},
            {"loop_0": {"ensures": ["x)"]}},
        ]:
            with self.assertRaises(ValueError):
                proof_program(task, candidate)
        proof = json.loads((DATA / "lc69" / "manual.json").read_text())["proof"]
        source = proof_program(task, proof)
        self.assertIn("invariant left * left <= x;", source)
        self.assertIn("ensures " + task["spec"].ensures[-1] + ";", source)

    def test_replay(self):
        trace = """*** MODEL
k!0 -> {
  3 -> 5
  else -> 1
}
*** STATE <initial>
  a -> (_ (as-array) (k!0))
  n -> 4
  tmp -> 10
*** END_STATE
*** STATE loop.backedge
  i -> 4
  s -> 6
*** END_STATE
*** END_MODEL"""
        final = replay(trace, "s == n", "s := s + a[i];")[-1]["values"]
        self.assertEqual(
            final, {"a": {"3": "5", "else": "1"}, "n": "4", "i": "4", "s": "6"}
        )

    def test_pass_and_success(self):
        records = {
            "x": [{"passed": v} for v in [False, True, False, False, True]],
            "y": [{"passed": False}] * 5,
        }
        result = summarize(records, "proof", 5)
        self.assertAlmostEqual(result["Pass@1"], 0.2)
        self.assertAlmostEqual(result["Pass@2"], 0.35)
        self.assertEqual(result["Pass@5"], 0.5)
        self.assertEqual(result["Success@1"], 0)
        self.assertEqual(result["Success@2"], 0.5)
        self.assertNotIn("Pass@1", summarize(records, "repair", 5))

    @patch("evaluate.complete", return_value="{}")
    @patch("evaluate.grade")
    def test_repair_budget(self, grade, complete_mock):
        grade.side_effect = [(False, {"message": "failed obligation"}), (True, {})]
        rows = trials(toy(), "repair", 5, 1)
        self.assertEqual(len(rows), 2)
        self.assertIn("failed obligation", complete_mock.call_args.args[0])
        grade.side_effect = None
        grade.return_value = True, {}
        self.assertEqual(len(trials(toy(), "proof", 5, 1)), 5)
        self.assertNotIn("failed obligation", complete_mock.call_args.args[0])

    def test_missing_configuration(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("urllib.request.urlopen") as network,
        ):
            with self.assertRaises(ValueError):
                complete("")
            network.assert_not_called()

    def test_inconclusive_is_not_success(self):
        output = (
            "Boogie program verifier finished with 1 verified, 0 errors, 1 inconclusive"
        )
        with patch(
            "verification.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, output, ""),
        ):
            self.assertFalse(check(toy()["template"], 1)[0])

    @unittest.skipUnless(shutil.which("clang"), "Clang is optional")
    def test_c_driver_syntax(self):
        for name in IDS:
            task = load(name)
            source = task["code"] + "\n" + driver(task)[0]
            subprocess.run(
                ["clang", "-std=c11", "-fsyntax-only", "-x", "c", "-"],
                input=source,
                text=True,
                check=True,
            )

    @unittest.skipUnless(shutil.which("boogie"), "Boogie is optional")
    def test_boogie_types_without_solving(self):
        with tempfile.TemporaryDirectory() as directory:
            files = []
            for name in IDS:
                task = load(name)
                for kind, source in [
                    ("proof", task["template"]),
                    ("spec", spec_program(task, {"ensures": ["true"]})),
                    ("answer", (DATA / name / "answer.bpl").read_text()),
                ]:
                    path = Path(directory) / f"{name}_{kind}.bpl"
                    path.write_text(source)
                    files.append(path.name)
            proc = subprocess.run(
                ["boogie", "-noVerify", "-verifySeparately", *files],
                cwd=directory,
                text=True,
                capture_output=True,
                check=True,
            )
            self.assertEqual(
                proc.stdout.count("0 verified, 0 errors"), len(files), proc.stdout
            )


@unittest.skipUnless(
    shutil.which("boogie") and shutil.which("z3"), "Boogie and Z3 are optional"
)
class VerifierUnitTests(unittest.TestCase):
    def test_exit_assertions(self):
        task = toy()
        self.assertTrue(
            check(proof_program(task, {"assertions": ["result > 0"]}), 4)[0]
        )
        self.assertFalse(
            check(proof_program(task, {"assertions": ["result < 0"]}), 4)[0]
        )
        with self.assertRaises(ValueError):
            proof_program(task, {"assertions": ["true; assume false"]})

    def test_equivalence(self):
        task = toy()
        for pre, post, expected in [
            ("in_x >= 0", "result - 1 == in_x", True),
            ("false", "result == in_x + 1", False),
            ("in_x >= 0", "true", False),
        ]:
            program = spec_program(task, {"requires": [pre], "ensures": [post]})
            self.assertEqual(check(program, 4)[0], expected)

    def test_non_vacuity(self):
        self.assertTrue(check(toy()["template"], 4)[0])
        empty = toy()["template"].replace("requires in_x >= 0;", "requires false;")
        self.assertFalse(check(empty, 4)[0])

    def test_counterexample(self):
        source = toy()["template"].replace(
            "ensures result == in_x + 1;", "ensures result < 0;"
        )
        counts, info = invoke(source, 4)
        self.assertEqual(counts, (0, 1))
        self.assertEqual(info["obligation"], "ensures result < 0;")
        self.assertIn("result", info["path"][-1]["values"])
        self.assertNotIn("has_returned", info["path"][-1]["values"])


if __name__ == "__main__":
    unittest.main()
