"""Early task bindings must survive with their late terminal events."""
import tempfile
import unittest

from dsh_token_recycler.sources import OriginalStore, restore
from dsh_token_recycler.tokens import TokenCounter
from dsh_token_recycler.tool_output import compress_tool
from dsh_token_recycler.tool_output.handlers import logs
from dsh_token_recycler.tool_output.handlers.search import Hit


class LogTraceEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counter = TokenCounter()

    def test_interleaved_traces_keep_subject_and_terminal_event(self):
        lines = [f'INFO orchard crew Plot{i} accepted "traceId": "p-{i}"' for i in range(180)]
        lines += [f'INFO trace_id=p-{i} finished cultivar=stock{i * 17}' for i in reversed(range(180))]
        result = compress_tool("\n".join(lines), "Which cultivar was collected by Plot71?", 1024,
                               self.counter, tool="bash", command="tail -n 500 orchard.log")
        self.assertTrue(result["changed"])
        self.assertEqual(result["category"], "log")
        self.assertLessEqual(self.counter.text(result["text"]), 1024)
        self.assertIn(lines[71], result["text"].splitlines())
        self.assertIn("INFO trace_id=p-71 finished cultivar=stock1207", result["text"].splitlines())

    def test_grep_retains_original_location_and_upstream_notice(self):
        source = ["INFO routine audit check " + str(i) for i in range(120)]
        source[12] = "INFO survey Atlas was started TRACE-ID=0cafe"
        source[71] = "WARN trace.id=0cafe cancelled reason=weather"
        source[20] = "WARN trace.id=0cafe000 cancelled reason=radio"
        notice = "(Full grep result stored at: mem://original)"
        raw = "Found 121 of 180 matches\n\na.log\n" + "\n".join(
            f"Line {i}: {line}" for i, line in enumerate(source, 1))
        raw += "\n\nb.log\nLine 1: WARN trace.id=0cafe cancelled reason=clock\n\n" + notice
        view = logs.compress(raw, "Why was survey Atlas cancelled?", 150, self.counter)
        self.assertIn("a.log:13:" + source[12], view.splitlines())
        self.assertIn("a.log:72:" + source[71], view.splitlines())
        self.assertTrue(view.endswith(notice))
        self.assertLessEqual(self.counter.text(view), 150)

    def test_stage_starts_and_retry_do_not_close_the_task_or_join_the_next_run(self):
        rows = [
            "INFO kiln Tundra accepted trace=T-8",
            "INFO trace=T-81 completed result=wrong-prefix",
            "INFO worker started trace=T-8",
            "WARN trace=T-8 attempt 1 failed; retrying",
            "INFO second phase started trace=T-8",
            "INFO trace=T-8 phase cooling finished",
            "INFO trace=T-8 worker finished receipt=interim",
            "INFO trace=T-8 completed receipt=glazed",
            "INFO kiln Delta accepted trace=T-8",
            "INFO trace=T-8 completed receipt=wrong-run",
        ]
        self.assertEqual(logs._trace_pairs(rows, None, [0]), [(0, 7)])

    def test_cross_file_link_requires_unique_full_distributed_id(self):
        for trace, connected in [("51b473dfac5c44858e6ec8d4e06ab2c4", True),
                                 ("1b0242ae-cffb-4de2-b19e-9057c8dbbfa4", True),
                                 ("s-19", False), ("unknown", False)]:
            with self.subTest(trace=trace):
                # Native grep sorts by file; its terminal record can precede the task binding.
                hits = [Hit("archive.log", 12, f"INFO trace={trace} succeeded bin=M5"),
                        Hit("intake.log", 80, f"INFO parcel zephyr was accepted trace={trace}")]
                lines = [hit.text for hit in hits]
                self.assertEqual(logs._trace_pairs(lines, hits, [1]), [(1, 0)] if connected else [])
                hits.append(Hit("backup.log", 31, f"INFO trace={trace} succeeded bin=Q8"))
                self.assertEqual(logs._trace_pairs([hit.text for hit in hits], hits, [1]), [])

    def test_trace_never_links_ambiguous_fields_or_unidentified_events(self):
        for line in ('INFO accepted trace=NONE', 'INFO accepted parent_trace_id=abc',
                     'INFO accepted trace="abc def"', 'INFO accepted trace=abc trace=def'):
            with self.subTest(line=line):
                self.assertEqual(logs._trace_pairs(
                    [line, "INFO trace=abc finished", "INFO trace=NONE finished"], None, [0]), [])

    def test_oversize_link_uses_existing_fallback_without_partially_claiming_the_result(self):
        raw = ("INFO sample Peridot accepted trace=k17\n"
               "INFO trace=k17 completed payload=" + " ".join(str(i) for i in range(1800)))
        with tempfile.TemporaryDirectory() as directory:
            store = OriginalStore(directory)
            result = compress_tool(raw, "What was returned for Peridot?", 1024, self.counter,
                                   kind="log", store=store, overflow="reference")
            self.assertEqual(result["reason"], "reference_no_safe_view")
            self.assertLessEqual(result["output_tokens"], 1024)
            self.assertEqual(restore(store, result["source_id"]), raw)
