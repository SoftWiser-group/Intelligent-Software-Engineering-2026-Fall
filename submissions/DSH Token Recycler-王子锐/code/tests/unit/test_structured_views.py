"""Source fidelity, fail-open formats and mandatory evidence across three compressors."""
import json
import unittest

from dsh_token_recycler.json_codec import lookup_pointer
from dsh_token_recycler.tool_output.handlers import html_output, structured, terminal


class CharacterCounter:
    def text(self, text):
        return len(text)


class StructuredViews(unittest.TestCase):
    counter = CharacterCounter()

    def test_nested_json_points_to_whole_records(self):
        rows = [{"id": n, "status": "ok", "error": None} for n in range(60)]
        rows[41].update(status="failed", error="E_TIMEOUT")
        data = {"payload": {"items/list": rows}, "meta": {"version": "1"}}
        view = structured.compress(json.dumps(data), "Which job failed?", 250, self.counter)
        self.assertLessEqual(len(view), 250)
        result = json.loads(view)
        self.assertEqual(result["total"], 61)
        self.assertLess(len(result["records"]), result["total"])
        self.assertIn({"path": "/payload/items~1list/41", "value": rows[41]}, result["records"])
        for row in result["records"]:
            self.assertEqual(row["value"], lookup_pointer(data, row["path"]))

    def test_minification_preserves_exact_numbers(self):
        raw = '{  "v" : 1.12345678901234567890123, "e" : 3e+11 }'
        self.assertEqual(structured.compress(raw, "", 45, self.counter),
                         '{"v":1.12345678901234567890123,"e":3e+11}')

    def test_jsonl_positions_include_blank_lines_and_rare_state(self):
        lines = [json.dumps({"verb": "ack", "status": "ok"}) if i % 2 else "" for i in range(100)]
        lines[73] = json.dumps({"verb": "enqueue", "status": "suspended"})
        for variant in ("jsonl", ""):
            result = json.loads(structured.compress("\n".join(lines), "", 105, self.counter,
                                                    variant=variant))
            self.assertEqual(result["total"], 50)
            self.assertIn({"line": 74, "value": json.loads(lines[73])}, result["records"])

    def test_invalid_json_is_never_partially_selected(self):
        for data in ('{"id":1,"id":2}', '{"n":NaN}', '{"id":1}\nmalformed'):
            self.assertIsNone(structured.compress(data, "", 100, self.counter))
        self.assertIsNone(structured.compress('["immutable-identifier"]', "", 5, self.counter))

    def test_terminal_preserves_failure_and_exit_during_redraw(self):
        lines = [f"ok item {n}" for n in range(150)]
        lines[60] = "\x1b[31mValueError: item marker missing\x1b[0m\rretrying"
        lines[120] = "exit code 7"
        view = terminal.compress("\n".join(lines), "", 260, self.counter)
        self.assertLessEqual(len(view), 260)
        self.assertIn("ValueError: item marker missing", view)
        self.assertIn("exit code 7", view)
        self.assertNotIn("\x1b", view)

    def test_terminal_progress_and_mandatory_information(self):
        self.assertEqual(terminal.compress("0%\r50%\r100%\r\nOK", "", 50, self.counter),
                         "100%\nOK")
        self.assertIsNone(terminal.compress("\n".join(["FATAL retained"] * 50), "", 80, self.counter))
        self.assertIsNone(terminal.compress("binary\x00data", "", 50, self.counter))

    def test_article_extraction_and_layout_passthrough(self):
        story = "<p>Applications close on May 12. " + "Details are available. " * 12 + "</p>"
        article = "<article><h1>Grant award</h1>" + story + "</article>"
        html = "<body><nav>Hidden menu</nav>" + article + "<footer>Footer</footer></body>"
        view = html_output.compress(html, "When do applications close?", 520, self.counter)
        self.assertIn("Grant award", view)
        self.assertIn("May 12", view)
        self.assertNotIn("Hidden menu", view)
        self.assertNotIn("Footer", view)
        self.assertIsNone(html_output.compress(html, "What is the CSS selector?", 520, self.counter))
        listing = "<body><main>" + article * 2 + "</main></body>"
        self.assertIsNone(html_output.compress(listing, "", 520, self.counter))
        form = "<body><main>" + story + "<form><input></form></main></body>"
        self.assertIsNone(html_output.compress(form, "", 520, self.counter))


if __name__ == "__main__":
    unittest.main()
