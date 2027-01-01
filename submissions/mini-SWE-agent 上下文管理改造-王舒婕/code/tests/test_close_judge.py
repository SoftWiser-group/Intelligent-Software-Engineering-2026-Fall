import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from close_judge import CloseJudge, parse_judge_text
from experience import ExperienceBook


def test_parse_judge_text_object_and_fence():
    text = """```json
    {"verdicts":[
      {"error_id":"a","decision":"fixed","confidence":0.9,"reason":"ok"},
      {"error_id":"b","decision":"nope","confidence":1,"reason":"x"}
    ]}
    ```"""
    rows = parse_judge_text(text)
    assert [row["error_id"] for row in rows] == ["a"]
    assert rows[0]["decision"] == "fixed"
    flat = parse_judge_text('{"error_id":"c","decision":"unrelated","confidence":"0.4","reason":"other"}')
    assert flat == [{"error_id": "c", "decision": "unrelated", "confidence": 0.4, "reason": "other"}]


def test_close_judge_respects_budget_and_call_cap():
    calls = []

    def complete(messages):
        calls.append(messages)
        return json.dumps({"verdicts": [{"error_id": "x", "decision": "fixed", "confidence": 0.9, "reason": "x"}]})

    judge = CloseJudge(complete=complete, cost_limit=0.5, get_spent=lambda: 0.46, max_calls=3)
    assert judge([{"error_id": "x"}]) == []
    assert calls == []
    judge = CloseJudge(complete=complete, cost_limit=0.5, get_spent=lambda: 0.1, max_calls=1)
    assert judge([{"error_id": "x"}])[0]["decision"] == "fixed"
    assert judge([{"error_id": "x"}]) == []
    assert len(calls) == 1


def test_grep_debug_stays_open_unless_judge_fixes():
    fail_cmd = "python tests/runtests.py admin_inlines.tests.TestInlineMedia.test_inline_media_only_inline"
    fail_out = (
        "FAIL: test_inline_media_only_inline (admin_inlines.tests.TestInlineMedia)\n"
        "AssertionError: lists differ\n\nFAILED (failures=1)\n"
    )
    book = ExperienceBook("grep-judge")
    book.observe_turn(
        [{"command": fail_cmd}],
        [{"extra": {"returncode": 1, "raw_output": fail_out}}],
        [0, 1],
    )
    asked = []

    def unrelated(candidates):
        asked.append(candidates)
        return [{"error_id": candidates[0]["error_id"], "decision": "unrelated", "confidence": 0.99, "reason": "grep hid FAIL"}]

    book.observe_turn(
        [{"command": fail_cmd + " 2>&1 | grep JS_LISTS | head"}],
        [{"extra": {"returncode": 0, "raw_output": "JS_LISTS ['admin/js/jquery.min.js']\n"}}],
        [2, 3],
        judge=unrelated,
    )
    assert next(iter(book.cases.values()))["closed"] is False
    assert asked and "JS_LISTS" in asked[0][0]["output"]


def test_covering_rerun_cheap_closes_without_judge():
    book = ExperienceBook("cover-judge")
    book.observe_turn(
        [{"command": "python tests/runtests.py forms_tests.tests.test_media"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": (
                "FAIL: test_combine_media (forms_tests.tests.test_media.FormsMediaTestCase)\n"
                "FAILED (failures=1)\n"
            ),
        }}],
        [0, 1],
    )
    asked = []
    events = book.observe_turn(
        [{"command": "python tests/runtests.py forms_tests.tests.test_media.FormsMediaTestCase 2>&1 | tail -20"}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 8 tests in 0.04s\nOK\n"}}],
        [2, 3],
        judge=lambda candidates: asked.append(candidates) or [],
    )
    assert any(event["event_type"] == "case_closed" for event in events)
    assert next(iter(book.cases.values()))["close_reason"] == "tests_passed"
    assert asked == []


def test_abandoned_and_ls_do_not_close():
    book = ExperienceBook("abandon")
    book.observe_turn(
        [{"command": "python /tmp/repro.py"}],
        [{"extra": {"returncode": 1, "raw_output": "AttributeError: type object 'X' has no attribute 'cols'\n"}}],
        [0, 1],
    )
    asked = []

    def abandoned(candidates):
        asked.append(True)
        return [{"error_id": candidates[0]["error_id"], "decision": "abandoned", "confidence": 0.99, "reason": "stopped"}]

    book.observe_turn(
        [{"command": "ls"}],
        [{"extra": {"returncode": 0, "raw_output": "README\n"}}],
        [2, 3],
        judge=abandoned,
    )
    assert asked == []
    book.observe_turn(
        [{"command": "python /tmp/repro.py --check"}],
        [{"extra": {"returncode": 0, "raw_output": "ok\n"}}],
        [4, 5],
        judge=abandoned,
    )
    assert asked == [True]
    assert next(iter(book.cases.values()))["closed"] is False


def test_piped_same_core_with_verdict_cheap_closes():
    cmd = "python tests/runtests.py aggregation.tests.AggregateTestCase 2>&1 | tail -5"
    fail = "FAIL: test_x (aggregation.tests.AggregateTestCase)\nFAILED (failures=1)\n"
    book = ExperienceBook("pipe-ok")
    book.observe_turn(
        [{"command": cmd}],
        [{"extra": {"returncode": 0, "raw_output": fail}}],
        [0, 1],
    )
    asked = []
    book.observe_turn(
        [{"command": "python tests/runtests.py aggregation.tests.AggregateTestCase 2>&1 | tail -8"}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 4 tests in 0.02s\nOK\n"}}],
        [2, 3],
        judge=lambda candidates: asked.append(candidates) or [],
    )
    assert next(iter(book.cases.values()))["closed"] is True
    assert next(iter(book.cases.values()))["close_reason"] == "tests_passed"
    assert asked == []


def test_git_stash_not_sent_to_judge():
    book = ExperienceBook("stash-judge")
    book.observe_turn(
        [{"command": "python tests/runtests.py migrations"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "FAIL: test_plan (migrations.test_commands.MigrateTests)\nFAILED (failures=1)\n",
        }}],
        [0, 1],
    )
    asked = []
    book.observe_turn(
        [{"command": "git stash && python tests/runtests.py migrations; git stash pop"}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 40 tests in 0.2s\nOK\n"}}],
        [2, 3],
        judge=lambda candidates: asked.append(candidates) or [],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    assert asked == []


def test_close_judge_allow_sweep_extends_cap():
    calls = []

    def complete(messages):
        calls.append(messages)
        return json.dumps({"verdicts": [{"error_id": "x", "decision": "fixed", "confidence": 0.9, "reason": "x"}]})

    judge = CloseJudge(complete=complete, max_calls=1)
    assert judge([{"error_id": "x"}])[0]["decision"] == "fixed"
    assert judge([{"error_id": "x"}]) == []
    judge.allow_sweep(extra=1)
    assert judge([{"error_id": "x"}])[0]["decision"] == "fixed"
    assert len(calls) == 2
