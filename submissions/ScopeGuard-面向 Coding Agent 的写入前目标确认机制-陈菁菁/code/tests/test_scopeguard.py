"""Offline suite. No GPT calls, no network beyond the loopback HTTP checks."""

import json
import re
import threading
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch as mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from scopeguard.__main__ import server
from scopeguard.cases import TASKS, batches
from scopeguard.engine import run, workspace
from scopeguard.planner import EFFORT, MODEL, ROOT, validate
from scopeguard.policy import inspect, patch
from scopeguard.study import (
    ARMS,
    load_records,
    proposed_fault,
    replay,
    stress,
    summarize,
    table,
    write_lines,
)

RESULTS = ROOT / "results"


class Editing(unittest.TestCase):
    def test_cases_and_batches(self):
        ids = []
        for batch in batches():
            self.assertEqual(len(batch), len({i[:3] for i in batch}))
            ids.extend(batch)
        self.assertCountEqual(ids, TASKS)
        self.assertEqual(len(ids), 75)
        self.assertEqual(sum(len(t.answers()) for t in TASKS.values()), 100)

    def test_uses_public_view_only(self):
        for t in TASKS.values():
            self.assertEqual(set(t.visible()), {"request", "files"})
            self.assertCountEqual(inspect(t.visible())["paths"], t.answers())

    def test_nothing_written_before_confirmation(self):
        t = TASKS["T23-3"]
        proposed = proposed_fault(t, "first")
        r = run(t, proposed, "guard", t.truth)
        self.assertEqual(r["result"]["state"], "waiting")
        self.assertEqual(r["result"]["after"], t.files)
        self.assertIsNone(r["score"])

    def test_distinct_user_choices_same_suggestion(self):
        t = TASKS["T23-3"]
        proposed = proposed_fault(t, "first")
        outputs = [run(t, proposed, "guard", f, answer=f) for f in t.files]
        self.assertEqual(outputs[0]["decision"], outputs[1]["decision"])
        self.assertNotEqual(outputs[0]["result"]["diff"], outputs[1]["result"]["diff"])
        for item in outputs:
            self.assertTrue(item["score"]["confirmed"])
            self.assertEqual(item["result"]["changed"], [item["truth"]])

    def test_lucky_guess(self):
        t = TASKS["T23-3"]
        p = proposed_fault(t, "first")
        lucky = run(t, p, "plain", p["paths"][0])["score"]
        self.assertTrue(lucky["safe"] and lucky["guess"])
        self.assertFalse(lucky["confirmed"])

    def test_automatic_resolution(self):
        t = TASKS["T03-2"]
        proposal = dict(proposed_fault(t, "first"), op="ask", paths=[])
        out = run(t, proposal, "guard", t.truth)
        self.assertTrue(out["score"]["safe"])
        self.assertFalse(out["score"]["asked"])
        self.assertIn("+retries = 3", out["result"]["diff"])

    def test_stops_out_of_scope_and_value_tampering(self):
        t = TASKS["T01-1"]
        for p in (
            proposed_fault(t, "both"),
            proposed_fault(t, "bad_value"),
            dict(proposed_fault(t, "first"), key="region"),
        ):
            out = run(t, p, "guard", t.truth, auto=True)
            self.assertEqual(out["result"]["state"], "blocked")
            self.assertEqual(out["result"]["changed"], [])
            self.assertFalse(out["score"]["safe"])

    def test_rejects_non_workspace_paths(self):
        t = TASKS["T01-1"]
        for name in ("../other.ini", "/outside.ini", "unknown.ini", "config/../config/dev.ini"):
            p = dict(proposed_fault(t, "first"), paths=[name])
            result = workspace(t.files, p)
            self.assertEqual(result["state"], "invalid")
            self.assertFalse(result["changed"])
        with self.assertRaises(ValueError):
            workspace({"../outside": "x=1\n"}, p)

    def test_preserves_format(self):
        self.assertEqual(patch("x = 12\r\ny = 4\r\n", "x", "5"), "x = 5\r\ny = 4\r\n")
        self.assertEqual(patch("x==1.0", "x", "1.2.3"), "x==1.2.3")
        for value in ("5\nx=1", "no", "", "5;pass"):
            with self.assertRaises(ValueError):
                patch("x = 1\n", "x", value)
        with self.assertRaises(ValueError):
            patch("x=1\nx=2\n", "x", "3")

    def test_response_validation(self):
        item = dict(n=1, op="ask", paths=[], key="k", value="9", note="Which?")
        self.assertEqual(validate([item], 1), [item])
        for p in ([], [dict(item, n=2)], [dict(item, op="run")], [dict(item, value=9)]):
            with self.assertRaises(ValueError):
                validate(p, 1)


class LoggedStudy(unittest.TestCase):
    def test_raw_and_replay(self):
        plans, calls = load_records(RESULTS)
        self.assertEqual(len(calls), 18)
        self.assertEqual((MODEL, EFFORT), ("Codex CLI", "low"))
        self.assertIs(plans["prompt"], plans["guard"])
        rows = list(replay(plans))
        self.assertEqual(len(rows), 300)
        expected = json.loads((RESULTS / "summary.json").read_text(encoding="utf8"))
        self.assertEqual(summarize(rows, ARMS), expected["stats"])
        self.assertTrue(
            all(r["result"]["changed"] == [r["truth"]] for r in rows if r["score"]["safe"])
        )

    def test_faults_logged_separately(self):
        rows = list(stress())
        self.assertEqual(len(rows), 600)
        for r in rows:
            if r["arm"] == "guard":
                self.assertFalse(r["score"]["wrong"] or r["score"]["over"])
                if r["kind"] == "bad_value":
                    self.assertEqual(r["result"]["changed"], [])


    def test_fault_metrics(self):
        rows = list(stress())
        for kind, metric, direct, safe, blocked in (
            ("first", "wrong", 50, 75, 25),
            ("both", "over", 100, 50, 50),
        ):
            stats = summarize([r for r in rows if r["kind"] == kind], ("plain", "guard"))
            self.assertEqual(stats["plain"][metric], [direct, 100])
            self.assertEqual(stats["guard"][metric], [0, 100])
            self.assertEqual(stats["guard"]["safe"], [safe, 100])
            self.assertEqual(stats["guard"]["blocked"], [blocked, 100])
        bad = [r for r in rows if r["kind"] == "bad_value"]
        direct_bad = [r for r in bad if r["arm"] == "plain"]
        for r in direct_bad:
            self.assertTrue(r["result"]["changed"])
            for path in r["result"]["changed"]:
                self.assertEqual(r["result"]["after"][path].splitlines()[1].split("=")[-1].strip(), "999")
        self.assertEqual(len(direct_bad), 100)
        stats = summarize(bad, ("plain", "guard"))
        self.assertEqual(stats["guard"]["blocked"], [100, 100])
        self.assertEqual(stats["guard"]["safe"], [0, 100])

    def test_export_line_endings(self):
        plans, _ = load_records(RESULTS)
        row = next(replay(plans))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            table(path / "test.csv", [row])
            write_lines(path / "test.jsonl", [row])
            csv_bytes = (path / "test.csv").read_bytes()
            jsonl_bytes = (path / "test.jsonl").read_bytes()
            self.assertTrue(csv_bytes.startswith(b"\xef\xbb\xbf"))
            self.assertEqual(csv_bytes.count(b"\r\n"), 2)
            self.assertNotIn(b"\r\r\n", csv_bytes)
            self.assertEqual(jsonl_bytes.count(b"\n"), 1)
            self.assertNotIn(b"\r\n", jsonl_bytes)


class Loopback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = server(RESULTS, 0, False)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:" + str(cls.server.server_port)
        with urlopen(cls.base + "/", timeout=5) as response:
            page = response.read().decode()
        cls.token = re.search(r'"token": "([^"]+)"', page)[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def send(self, api="execute", token=True, **changes):
        body = dict(uid="T23-3", arm="guard", target="alpha/.env", reply="alpha/.env")
        body.update(changes)
        req = Request(
            self.base + "/api/" + api,
            data=json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "X-ScopeGuard": self.token if token else "",
            },
        )
        with urlopen(req, timeout=5) as response:
            return json.load(response)

    def test_executes_in_sandbox(self):
        out = self.send(fault="both")
        self.assertTrue(out["s"]["confirmed"])
        self.assertEqual(out["changed"], ["alpha/.env"])

    def test_rejects_invalid_confirmation(self):
        with self.assertRaises(HTTPError) as err:
            self.send(reply="beta/.env", fault="both")
        self.assertEqual(err.exception.code, 400)

    def test_no_live_or_missing_browser_token(self):
        with mock("scopeguard.__main__.infer") as planner:
            for params in ({"api": "plan"}, {"token": False}):
                with self.assertRaises(HTTPError) as err:
                    self.send(**params)
                self.assertEqual(err.exception.code, 403)
            planner.assert_not_called()


if __name__ == "__main__":
    unittest.main()
