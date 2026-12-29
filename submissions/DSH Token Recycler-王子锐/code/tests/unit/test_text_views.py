"""Offline checks for source locations, query ranking and unified-diff structure."""
import json
import unittest

from dsh_token_recycler.tool_output.handlers import diff, logs, search


class Characters:
    """One Unicode character per test token. Packing stays independently checkable."""
    @staticmethod
    def text(s):
        return len(s)


class TextViews(unittest.TestCase):
    def test_search_diversity_and_locations(self):
        rows = [f"a.py:{i}:ordinary match" for i in range(1, 150)]
        rows += ["b.py:29:critical_token found", "c.py:40:more data"]
        view = search.compress("\n".join(rows), "critical_token", 165, Characters())
        self.assertIn("b.py:29:critical_token found", view)
        self.assertIn("c.py:40:more data", view)
        self.assertIn("a.py:", view)
        self.assertLessEqual(len(view), 165)

    def test_grep_context_and_mixed_diagnostic(self):
        rows = ["x.py-3-neighbor", "x.py:4:needle", "x.py-5-after", "--"]
        rows += [f"x.py:{i}:other" for i in range(10, 60)]
        view = search.compress("\n".join(rows), "needle", 110, Characters())
        self.assertIn("x.py-3-neighbor", view)
        self.assertIn("x.py:4:needle", view)
        self.assertIsNone(search.compress("\n".join(rows + ["rg: file could not be opened"]), "", 110, Characters()))

    def test_dsh_sections_and_spill(self):
        raw = "Found 42 of 100 matches\n\nf one\n"
        raw += "\n".join(f"Line {i}: padding" for i in range(1, 42))
        raw += "\n\nf two\nLine 4: needle\n\n(Full grep result stored at: mem://saved. Open this reference.)"
        view = search.compress(raw, "needle", 200, Characters())
        self.assertIn("f two:4:needle", view)
        self.assertIn("Found 42 of 100 matches", view)
        self.assertIn("mem://saved", view)
        self.assertLessEqual(len(view), 200)

    def test_rg_json_events(self):
        def event(i, text, typ="match"):
            return {"type": typ, "data": {"path": {"text": "片.py"}, "line_number": i, "lines": {"text": text + "\n"}}}
        events = [{"type": "begin", "data": {"path": {"text": "片.py"}}}]
        events += [event(i, "noise") for i in range(1, 50)]
        events += [event(50, "context", "context"), event(51, "needle")]
        view = search.compress("\n".join(map(json.dumps, events)), "needle", 100, Characters())
        self.assertIn("片.py:51:needle", view)
        self.assertIn("片.py-50-context", view)
        events[-1]["data"]["lines"] = {"bytes": "bmVlZGxl"}
        self.assertIsNone(search.compress("\n".join(map(json.dumps, events)), "needle", 100, Characters()))

    def test_log_error_context_and_stack(self):
        lines = ["INFO healthy"] * 80 + ["captured req=42", "ERROR E_DISK ticket42", "  at mount(local:8)"]
        lines += ["INFO healthy"] * 80 + ["completed with exit code 8"]
        view = logs.compress("\n".join(lines), "ticket42", 180, Characters())
        for fact in ("captured req=42", "ERROR E_DISK ticket42", "at mount(local:8)", "completed with exit code 8"):
            self.assertIn(fact, view)
        self.assertLessEqual(len(view), 180)

    def test_log_preserves_dsh_location(self):
        raw = "Found 42 matches\n\nservice.log\n" + "\n".join(
            f"Line {i}: " + ("ERROR E_QUOTA" if i == 41 else "INFO heartbeat") for i in range(1, 43))
        view = logs.compress(raw, "E_QUOTA", 135, Characters())
        self.assertIn("service.log:41:ERROR E_QUOTA", view)
        self.assertLessEqual(len(view), 135)

    def test_diff_replacement_pair_and_file_header(self):
        before = [f" context {i}" for i in range(20)]
        def patch(name, old, new):
            return "\n".join([f"diff --git a/{name} b/{name}", f"--- a/{name}", f"+++ b/{name}",
                              "@@ -1,21 +1,21 @@", *before, "-" + old, "+" + new])
        raw = patch("a.py", "filler", "filler2") + "\n" + patch("cache.py", "evict(false)", "evict(true)")
        view = diff.compress(raw, "evict cache", 150, Characters())
        self.assertIn("--- a/cache.py\n+++ b/cache.py\n@@ -1,21 +1,21 @@", view)
        self.assertIn("-evict(false)\n+evict(true)", view)
        self.assertNotIn("context 0\n", view)
        self.assertLessEqual(len(view), 150)

    def test_diff_metadata_and_invalid_stream(self):
        raw = "diff --git a/x b/y\nsimilarity index 100%\nrename from x\nrename to y"
        self.assertIn("rename from x\nrename to y", diff.compress(raw, "rename", 180, Characters()))
        self.assertIsNone(diff.compress("--- a/x\n+++ b/x\n@@ -1,3 +1,3 @@\n-bad\n+good", "", 200, Characters()))
        self.assertIsNone(diff.compress("--- a/x\n+++ b/x\n@@ -1 +1 @@\n-" + "a" * 200 + "\n+critical", "", 80, Characters()))

    def test_diff_plain_multifile_headers_and_no_newline(self):
        raw = "--- a/one\n+++ b/one\n@@ -1 +1 @@\n-old\n+new\n--- a/two\n+++ b/two\n@@ -1 +1 @@\n-old2\n+new2\n\\ No newline at end of file"
        self.assertIn("+++ b/two\n@@ -1 +1 @@\n-old2\n+new2\n\\ No newline at end of file",
                      diff.compress(raw, "two", 130, Characters()))


if __name__ == "__main__":
    unittest.main()
