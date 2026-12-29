"""Regression checks for the source pipeline. Does not execute model commands."""
import copy
import tempfile
import unittest
from pathlib import Path

from source_cases import ROOT, SOURCES, cases, digest, logpath, normalized, read, snapshot, variants
from verify_diagnosis import CONFIG, references, score_doc
from verify_source import verify_phase


class SourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = ROOT / "06_源码复现记录"
        cls.tasks = cases()
        cls.task = cls.tasks[0]
        cls.ref = references(cls.out / "测试日志")[cls.task["id"]]
        cls.record = cls.ref[1]
        cls.events = read(cls.out / "控制日志/logs/events.json")[cls.record["name"]]
        cls.contents = variants(cls.task)["long"]

    def test_manifest_and_reversible_mutations(self):
        self.assertEqual(len(snapshot()), 3429)
        for t in self.tasks:
            with self.subTest(task=t["id"]):
                data = variants(t)
                self.assertEqual(data["clean"], normalized((SOURCES / t["repo"] / t["src"]).read_bytes()))
                self.assertNotEqual(data["clean"], data["long"])
                self.assertEqual(data["restored"], data["clean"])

    def test_bad_patch_context_rejected(self):
        item = copy.deepcopy(self.task)
        item["mutations"][0]["old"] = "mismatch"
        with self.assertRaises(ValueError):
            variants(item)

    def test_wrong_file_import_rejected(self):
        row = copy.deepcopy(self.record)
        row["session"]["module"] = "other/module.py"
        with self.assertRaises(ValueError):
            verify_phase(self.out, self.task, "long", self.contents, row, self.events)

    def test_clean_module_in_mutated_phase_rejected(self):
        row = copy.deepcopy(self.record)
        row["session"]["sha256"] = digest(variants(self.task)["clean"])
        with self.assertRaises(ValueError):
            verify_phase(self.out, self.task, "long", self.contents, row, self.events)

    def test_corrupted_log_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            path = logpath(out, self.task, "long")
            path.parent.mkdir(parents=True)
            path.write_text("0 failed\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_phase(out, self.task, "long", self.contents, self.record, self.events)

    def test_missing_event_rejected(self):
        with self.assertRaises(ValueError):
            verify_phase(self.out, self.task, "long", self.contents, self.record, self.events[1:])

    def test_unrelated_trajectory_rejected(self):
        doc = read(self.out / "运行轨迹/click__formatting.raw.json")
        score_doc(doc, self.task["id"], "raw", self.ref, CONFIG["model"], False, False)
        doc["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            score_doc(doc, self.task["id"], "raw", self.ref, CONFIG["model"], False, False)


if __name__ == "__main__":
    unittest.main()
