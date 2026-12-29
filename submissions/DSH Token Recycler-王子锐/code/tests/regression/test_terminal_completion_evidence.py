"""Normal terminal completions compete for space with redraws and diagnostics."""
import unittest

from dsh_token_recycler.tokens import TokenCounter
from dsh_token_recycler.tool_output import compress_tool
from dsh_token_recycler.tool_output.handlers import terminal


class CharacterCounter:
    def text(self, text):
        return len(text)


class TerminalCompletionEvidence(unittest.TestCase):
    def test_question_selects_exact_job_among_many_successes(self):
        lines = [f"Render task finished: lens-array-{n:04d} artifact mirror{n}.ply" for n in range(350)]
        lines[203] = "Render task finished: lens-array-02 artifact north-prism.ply"
        lines[240] = "WARNING mesh vertex precision changed"
        raw = "\n".join(lines)
        counter = TokenCounter()
        result = compress_tool(raw, "Which artifact did lens-array-02 produce?", 1024, counter,
                               tool="bash", command="render-scene")
        self.assertEqual((result["category"], result["reason"]), ("terminal", "compressed"))
        self.assertLessEqual(counter.text(result["text"]), 1024)
        self.assertIn(lines[203], result["text"].splitlines())
        self.assertIn(lines[240], result["text"].splitlines())

    def test_two_queried_redraw_subjects_and_diagnostic_survive(self):
        raw = (
            "\x1b[32mDone: sampler_7 captured quartz\x1b[0m\r"
            "Done: sampler_70 captured ice\r"
            "WARN spindle realignment\r"
            "✓ sampler_8 captured mica\r"
            "starting next cycle"
        )
        view = terminal.compress(raw, "Which samples did sampler_7 and sampler_8 capture?",
                                 150, CharacterCounter())
        self.assertEqual(view.splitlines(), ["Done: sampler_7 captured quartz", "WARN spindle realignment",
                                             "✓ sampler_8 captured mica", "starting next cycle"])

    def test_unrelated_successes_remain_ordinary_redraws(self):
        raw = "finished kiln-501\rfinished kiln-50\rawaiting firing"
        for question in ("", "What finished for kiln-5?"):
            self.assertEqual(terminal.compress(raw, question, 100, CharacterCounter()), "awaiting firing")

    def test_inflight_statuses_do_not_displace_actual_completion(self):
        frames = [f"mill-K2: {n}% complete" for n in range(95)]
        frames += ["mill-K2: not yet completed", "waiting for mill-K2 to complete",
                   "mill-K2 completed certificate=green-ash", "queued next job"]
        view = terminal.compress("\r".join(frames), "Which certificate did mill-K2 issue?",
                                 85, CharacterCounter())
        self.assertEqual(view.splitlines(), frames[-2:])

    def test_cannot_silently_substitute_a_smaller_unrelated_success(self):
        raw = "OK: cart-7 " + "q" * 100 + "\nOK: cart-70 done\nWARN coupling worn\n"
        self.assertIsNone(terminal.compress(raw, "What happened to cart-7?", 55, CharacterCounter()))
