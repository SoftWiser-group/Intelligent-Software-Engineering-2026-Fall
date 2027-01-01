import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
SRC = Path(__file__).resolve().parents[2] / "mini-swe-agent" / "src"
for path in (str(SCRIPTS), str(SRC)):
    if path not in sys.path:
        sys.path.insert(0, path)

from experience import (
    ExperienceBook,
    classify_kind,
    command_stem,
    commands_related,
    extract_signature,
    make_error_id,
    missing_module_name,
    payload_command,
)
from minisweagent.environments.local import LocalEnvironment
from minisweagent.models.test_models import DeterministicToolcallModel, make_toolcall_output
from minisweagent.run.benchmarks.utils.batch_progress import RunBatchProgressManager


def _load_component_agent():
    path = SCRIPTS / "Component-Agent.py"
    spec = importlib.util.spec_from_file_location("component_agent", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["component_agent"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.ComponentAgent


ComponentAgent = _load_component_agent()


class FixtureEnvironment(LocalEnvironment):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.calls: dict[str, int] = {}

    def execute(self, action: dict, cwd: str = "") -> dict:
        command = action["command"]
        self.calls[command] = self.calls.get(command, 0) + 1
        if command == "probe":
            if self.calls[command] in (1, 3):
                return {
                    "returncode": 1,
                    "output": "ImportError: module unavailable\ntraceback line\n",
                    "exception_info": None,
                }
            return {
                "returncode": 0,
                "output": "Import succeeded after restoring the expected module path",
                "exception_info": None,
            }
        table = {
            "independent": (1, "AssertionError: another test still failing\n"),
            "continue": (0, "Second failure still under investigation"),
            "python -c pass": (0, "ok"),
            "unzip artifact.whl": (1, "unzip: command not found"),
            "python -m zipfile -e artifact.whl out": (0, "extracted"),
            "left": (1, "TypeError: io_write() missing required positional argument 'filename'"),
            "right": (0, "unrelated success"),
        }
        if command == "pytest tests/test_models.py":
            if self.calls[command] == 1:
                return {
                    "returncode": 1,
                    "output": "FAILED tests/test_models.py::test_roundtrip\nAssertionError: expected 1\n",
                    "exception_info": None,
                }
            return {"returncode": 0, "output": "1 passed", "exception_info": None}
        if command not in table:
            raise AssertionError(f"unexpected command {command!r}")
        code, output = table[command]
        return {"returncode": code, "output": output, "exception_info": None}


class RecordingModel(DeterministicToolcallModel):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.received = []

    def query(self, messages: list[dict], **kwargs) -> dict:
        self.received.append([dict(message) for message in messages])
        return super().query(messages, **kwargs)


def _tool(command: str) -> dict:
    return make_toolcall_output(
        None,
        [{
            "id": command,
            "type": "function",
            "function": {"name": "bash", "arguments": json.dumps({"command": command})},
        }],
        [{"command": command, "tool_call_id": command}],
    )


def _agent(output: Path, commands: list[str], instance_id: str = "exp-fixture") -> tuple[dict, list]:
    model = RecordingModel(outputs=[_tool(command) for command in commands])
    progress = RunBatchProgressManager(1)
    progress.on_instance_start(instance_id)
    agent = ComponentAgent(
        model,
        FixtureEnvironment(),
        progress_manager=progress,
        instance_id=instance_id,
        system_template="Original system prompt",
        instance_template="{{ task }}",
        step_limit=len(commands),
        cost_limit=0,
        output_path=output,
    )
    result = agent.run("Investigate observed errors.")
    assert result["exit_status"] == "LimitsExceeded"
    saved = json.loads(output.read_text(encoding="utf-8"))
    return saved, model.received


def test_extract_python_and_shell_signatures():
    assert extract_signature(
        1, "Traceback\nImportError: module unavailable\n", "", "python -c import x"
    ) == "ImportError: module unavailable"
    assert extract_signature(127, "unzip: command not found\n", "", "unzip foo") == "unzip: command not found"
    assert extract_signature(
        1,
        "FAILED tests/test_models.py::test_roundtrip\nAssertionError: expected 1\n",
        "",
        "pytest tests/test_models.py",
    ) == "failed_tests: tests/test_models.py::test_roundtrip"
    assert extract_signature(2, "boom", "", "git status") == "nonzero_exit:git"
    assert extract_signature(2, "boom", "", "cd /testbed && git status") == "nonzero_exit:git"
    assert make_error_id("ImportError: module unavailable") == "importerror-module-unavailable"
    assert classify_kind("ImportError: module unavailable", "python -c import x", "") == "probe"
    assert classify_kind("failed_tests: tests/test_a.py::test_b", "pytest tests/test_a.py", "") == "task"


def test_cd_and_is_stripped_before_stem():
    assert payload_command("cd /testbed && ls tests/order_by/") == "ls tests/order_by/"
    assert payload_command("cd /testbed && cd tests && python repro.py") == "python repro.py"
    assert command_stem("cd /testbed && python /tmp/repro.py") == "python"
    assert command_stem("cd /testbed && ls tests/order_by/") == "ls"
    assert command_stem("cd /testbed") == "cd"
    assert not commands_related(
        "cd /testbed && ls tests/",
        "cd /testbed && python /tmp/repro.py",
    )
    assert not commands_related(
        "cd /testbed && ls tests/",
        "cd /testbed && ls tests/order_by/",
    )
    assert commands_related(
        "unzip artifact.whl",
        "python -m zipfile -e artifact.whl out",
    )


def test_nonzero_exit_cd_is_not_recorded():
    assert extract_signature(2, "No such file or directory", "", "cd /testbed") is None
    assert extract_signature(
        2,
        "ls: cannot access 'tests/order_by/': No such file or directory\n",
        "",
        "cd /testbed && ls tests/order_by/",
    ) is None
    assert extract_signature(1, "cat: missing file\n", "", "cat /tmp/missing") is None
    assert extract_signature(1, "sed: no such file\n", "", "sed -n 1p /tmp/x") is None
    assert extract_signature(2, "boom", "", "git status") == "nonzero_exit:git"


def test_django_failed_summary_is_not_a_test_node():
    summary = "Ran 1 test in 0.002s\n\nFAILED (errors=2)\n"
    assert extract_signature(1, summary, "", "cd /testbed && python /tmp/test_fix.py") == (
        "failed_tests: unittest-failed"
    )
    mixed = (
        "django.db.utils.OperationalError: no such table: main.auth_group\n"
        "FAILED (errors=2)\n"
    )
    sig = extract_signature(1, mixed, "", "cd /testbed && python /tmp/test_fix.py")
    assert sig == "django.db.utils.OperationalError: no such table: main.auth_group"
    assert classify_kind(sig, "cd /testbed && python /tmp/test_fix.py", mixed) == "probe"


def test_django_11001_replay_does_not_use_cd_stem():
    book = ExperienceBook("django__django-11001")
    first = book.observe_turn(
        [{"command": "cd /testbed && python /tmp/repro.py"}],
        [{"extra": {"returncode": 1, "raw_output": "ModuleNotFoundError: No module named 'tests.order_by'\n"}}],
        [6, 7],
    )
    second = book.observe_turn(
        [{"command": "cd /testbed && ls tests/order_by/"}],
        [{"extra": {
            "returncode": 2,
            "raw_output": "ls: cannot access 'tests/order_by/': No such file or directory\n",
        }}],
        [8, 9],
    )
    listed = book.observe_turn(
        [{"command": "cd /testbed && ls tests/"}],
        [{"extra": {"returncode": 0, "raw_output": "admin_ordering null_fk_ordering order_with_respect_to ordering\n"}}],
        [10, 11],
    )
    observed = [event["error_signature"] for event in first + second if event["event_type"] == "error_observed"]
    assert observed == [
        "ModuleNotFoundError: No module named 'tests.order_by'",
    ]
    assert second == []
    assert "nonzero_exit:cd" not in {case["error_signature"] for case in book.cases.values()}
    assert "nonzero-exit-cd" not in book.cases
    assert "nonzero-exit-ls" not in book.cases
    missing_id = "modulenotfounderror-no-module-named-tests-order-by"
    assert book.cases[missing_id]["closed"] is False
    assert all(event["event_type"] != "case_closed" or event["error_id"] != missing_id for event in listed)
    first_hint, _ = book.retrieve()
    assert first_hint is not None
    assert "later succeeded" not in first_hint
    assert "Do not retry the failed command" not in first_hint
    assert "Still open" in first_hint
    imported = book.observe_turn(
        [{"command": "cd /testbed && python /tmp/repro.py"}],
        [{"extra": {"returncode": 0, "raw_output": "ORDER BY tests.order_by ok\n"}}],
        [12, 13],
    )
    assert any(
        event["event_type"] == "case_closed" and event["error_id"] == missing_id
        for event in imported
    )
    assert book.cases[missing_id]["closed"] is True
    close_hint, _ = book.retrieve()
    assert close_hint is not None
    assert "later succeeded" not in close_hint
    assert "order_with_respect_to" not in close_hint
    assert "imported successfully" in close_hint


def test_missing_module_name_and_ls_does_not_resolve():
    assert missing_module_name("ModuleNotFoundError: No module named 'tests.order_by'") == "tests.order_by"
    assert missing_module_name("ImportError: module unavailable") is None
    book = ExperienceBook("mod-ls")
    book.observe_turn(
        [{"command": "cd /testbed && python -c 'import missingpkg'"}],
        [{"extra": {"returncode": 1, "raw_output": "ModuleNotFoundError: No module named 'missingpkg'\n"}}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": "cd /testbed && ls"}],
        [{"extra": {"returncode": 0, "raw_output": "README\n"}}],
        [2, 3],
    )
    case = next(iter(book.cases.values()))
    assert case["closed"] is False
    book.observe_turn(
        [{"command": "cd /testbed && python -c 'import missingpkg'"}],
        [{"extra": {"returncode": 0, "raw_output": "ok\n"}}],
        [4, 5],
    )
    assert next(iter(book.cases.values()))["closed"] is True


def test_django_11179_replay_does_not_treat_errors_count_as_node():
    book = ExperienceBook("django__django-11179")
    events = book.observe_turn(
        [{"command": (
            "cd /testbed && cat > /tmp/test_fix.py <<'EOF'\n"
            "from django.test import TestCase\nEOF\n"
            "python /tmp/test_fix.py"
        )}],
        [{"extra": {
            "returncode": 1,
            "raw_output": (
                "django.db.utils.OperationalError: no such table: main.auth_group\n"
                "FAILED (errors=2)\n"
            ),
        }}],
        [17, 18],
    )
    observed = [event for event in events if event["event_type"] == "error_observed"]
    assert len(observed) == 1
    assert observed[0]["error_signature"] == (
        "django.db.utils.OperationalError: no such table: main.auth_group"
    )
    assert "failed-tests-errors-2" not in book.cases
    assert book.cases[observed[0]["error_id"]]["kind"] == "probe"


def test_probe_failure_closes_and_injects_on_next_query(tmp_path: Path):
    saved, queries = _agent(tmp_path / "closed.traj.json", ["probe", "probe", "independent", "continue"])
    kinds = [event["event_type"] for event in saved["component_events"]]
    assert kinds[0] == "error_observed"
    assert "case_closed" in kinds
    assert "experience_retrieved" in kinds
    assert kinds.count("error_observed") == 2
    assert "context_compacted" not in kinds
    observed = saved["component_events"][0]
    closed = next(event for event in saved["component_events"] if event["event_type"] == "case_closed")
    independent = next(
        event for event in saved["component_events"]
        if event["event_type"] == "error_observed" and event["error_id"] != observed["error_id"]
    )
    assert observed["message_range"] == [2, 3]
    assert closed["message_range"] == [2, 3]
    assert closed["closed"] is True
    assert closed["outcome"] == "resolved"
    assert "later succeeded" not in (closed.get("summary") or "")
    assert independent["error_signature"].startswith("AssertionError")
    assert saved["experience"]["cases"][independent["error_id"]]["closed"] is False
    retrieved = next(event for event in saved["component_events"] if event["event_type"] == "experience_retrieved")
    assert retrieved["retrieval_hits"]
    assert queries[1][-1]["role"] == "user"
    assert "Experience (this instance only)" in queries[1][-1]["content"]
    assert "later succeeded" not in queries[1][-1]["content"]
    assert saved["messages"][3]["tool_call_id"] == "probe"
    assert "module unavailable" in (saved["messages"][3].get("extra") or {}).get("raw_output", "")


def test_task_failure_does_not_close_on_unrelated_success(tmp_path: Path):
    saved, _ = _agent(
        tmp_path / "task.traj.json",
        ["pytest tests/test_models.py", "python -c pass"],
        instance_id="task-fixture",
    )
    kinds = [event["event_type"] for event in saved["component_events"]]
    assert kinds[0] == "error_observed"
    assert "case_closed" not in kinds
    assert saved["component_events"][0]["closed"] is False
    case = next(iter(saved["experience"]["cases"].values()))
    assert case["kind"] == "task"
    assert case["closed"] is False


def test_same_test_command_can_close_task_failure(tmp_path: Path):
    saved, _ = _agent(
        tmp_path / "task-close.traj.json",
        ["pytest tests/test_models.py", "pytest tests/test_models.py"],
        instance_id="task-close",
    )
    kinds = [event["event_type"] for event in saved["component_events"]]
    assert kinds[0] == "error_observed"
    assert "case_closed" in kinds
    observed = saved["component_events"][0]
    closed = next(event for event in saved["component_events"] if event["event_type"] == "case_closed")
    assert closed["message_range"] == observed["message_range"]


def test_env_probe_closes_on_alternative_command(tmp_path: Path):
    saved, queries = _agent(
        tmp_path / "unzip.traj.json",
        ["unzip artifact.whl", "python -m zipfile -e artifact.whl out", "continue"],
        instance_id="unzip-fixture",
    )
    kinds = [event["event_type"] for event in saved["component_events"]]
    assert kinds[0] == "error_observed"
    assert "case_closed" in kinds
    assert queries[1][-1]["role"] == "user"
    assert "command not found" in queries[1][-1]["content"]
    assert "later succeeded" not in queries[1][-1]["content"]
    assert "Do not retry `unzip artifact.whl`" in queries[2][-1]["content"]


def test_repeat_error_reopens_closed_case(tmp_path: Path):
    saved, _ = _agent(
        tmp_path / "reopen.traj.json",
        ["probe", "probe", "probe"],
        instance_id="reopen-fixture",
    )
    kinds = [event["event_type"] for event in saved["component_events"]]
    assert kinds[0] == "error_observed"
    assert "case_closed" in kinds
    assert kinds.count("error_observed") == 2
    observed = [event for event in saved["component_events"] if event["event_type"] == "error_observed"]
    assert observed[0]["error_id"] == observed[1]["error_id"]
    assert saved["experience"]["cases"][observed[0]["error_id"]]["closed"] is False


def test_parallel_tool_range_covers_both_calls(tmp_path: Path):
    model = RecordingModel(
        outputs=[
            make_toolcall_output(
                None,
                [
                    {
                        "id": "left",
                        "type": "function",
                        "function": {"name": "bash", "arguments": json.dumps({"command": "left"})},
                    },
                    {
                        "id": "right",
                        "type": "function",
                        "function": {"name": "bash", "arguments": json.dumps({"command": "right"})},
                    },
                ],
                [
                    {"command": "left", "tool_call_id": "left"},
                    {"command": "right", "tool_call_id": "right"},
                ],
            )
        ]
    )
    progress = RunBatchProgressManager(1)
    progress.on_instance_start("parallel")
    agent = ComponentAgent(
        model,
        FixtureEnvironment(),
        progress_manager=progress,
        instance_id="parallel",
        system_template="sys",
        instance_template="{{ task }}",
        step_limit=1,
        cost_limit=0,
        output_path=tmp_path / "parallel.traj.json",
    )
    agent.run("parallel tools")
    saved = json.loads((tmp_path / "parallel.traj.json").read_text(encoding="utf-8"))
    observed = saved["component_events"][0]
    assert observed["event_type"] == "error_observed"
    assert observed["message_range"] == [2, 4]
    assert [message.get("tool_call_id") for message in saved["messages"] if message.get("role") == "tool"] == [
        "left",
        "right",
    ]


def test_new_agent_does_not_see_other_instance_memory(tmp_path: Path):
    first, _ = _agent(tmp_path / "one.traj.json", ["probe", "probe"], instance_id="one")
    assert first["experience"]["cases"]
    second, queries = _agent(tmp_path / "two.traj.json", ["continue"], instance_id="two")
    assert second["experience"]["cases"] == {}
    assert all(event["event_type"] != "experience_retrieved" for event in second["component_events"])
    assert all(message.get("role") != "user" or "Experience" not in (message.get("content") or "") for message in queries[0][2:])


def test_no_compaction_events_or_dropped_failures(tmp_path: Path):
    saved, _ = _agent(tmp_path / "raw.traj.json", ["probe", "probe", "independent", "continue"])
    assert all(event["event_type"] != "context_compacted" for event in saved["component_events"])
    tool = saved["messages"][3]
    assert tool["role"] == "tool"
    assert tool["tool_call_id"] == "probe"
    assert "module unavailable" in tool["extra"]["raw_output"]


def test_unicode_decode_error_is_ignored():
    assert extract_signature(
        1,
        "UnicodeDecodeError: 'ascii' codec can't decode byte 0xff in position 0\n",
        "",
        "python /tmp/write.py",
    ) is None


def test_integrity_error_in_test_file_write_is_probe():
    command = (
        "cd /testbed && cat > /tmp/test_fix.py <<'EOF'\n"
        "import unittest\n"
        "from django.test import TestCase\n"
        "EOF\n"
        "python /tmp/test_fix.py"
    )
    output = "django.db.utils.IntegrityError: UNIQUE constraint failed\n"
    sig = extract_signature(1, output, "", command)
    assert sig == "django.db.utils.IntegrityError: UNIQUE constraint failed"
    assert classify_kind(sig, command, output) == "probe"


def test_product_exception_does_not_close_on_other_python_or_cat():
    book = ExperienceBook("astropy__astropy-14182")
    fail_cmd = "cd /testbed && python -c \"from astropy.io.ascii.rst import SimpleRSTData; print(SimpleRSTData.cols)\""
    book.observe_turn(
        [{"command": fail_cmd}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "AttributeError: type object 'SimpleRSTData' has no attribute 'cols'\n",
        }}],
        [4, 5],
    )
    hint, _ = book.retrieve()
    assert hint is not None
    assert "AttributeError" in hint
    assert "later succeeded" not in hint
    assert "Do not retry the failed command" not in hint
    book.observe_turn(
        [{"command": "cd /testbed && cat astropy/io/ascii/rst.py"}],
        [{"extra": {"returncode": 0, "raw_output": "class SimpleRSTData:\n    def __init__(self):\n        pass\n"}}],
        [6, 7],
    )
    case = next(iter(book.cases.values()))
    assert case["closed"] is False
    book.observe_turn(
        [{"command": "cd /testbed && python -c 'print(1)'"}],
        [{"extra": {"returncode": 0, "raw_output": "1\n"}}],
        [8, 9],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    closed_events = book.observe_turn(
        [{"command": fail_cmd}],
        [{"extra": {"returncode": 0, "raw_output": "ok\n"}}],
        [10, 11],
    )
    assert any(event["event_type"] == "case_closed" for event in closed_events)
    close_hint, _ = book.retrieve()
    assert "later succeeded" not in (close_hint or "")
    assert "class SimpleRSTData" not in (close_hint or "")
    assert "returned 0" in (close_hint or "")


def test_operational_error_not_closed_by_sed_or_ls():
    book = ExperienceBook("django__django-11179")
    fail_cmd = (
        "cd /testbed && cat > /tmp/test_fix.py <<'EOF'\n"
        "from django.test import TestCase\nEOF\n"
        "python /tmp/test_fix.py"
    )
    book.observe_turn(
        [{"command": fail_cmd}],
        [{"extra": {
            "returncode": 1,
            "raw_output": (
                "django.db.utils.OperationalError: no such table: main.auth_group\n"
                "FAILED (errors=2)\n"
            ),
        }}],
        [17, 18],
    )
    book.observe_turn(
        [{"command": "cd /testbed && sed -n '1,20p' tests/migrations/test_operations.py"}],
        [{"extra": {"returncode": 0, "raw_output": "class OperationTests:\n    pass\n"}}],
        [19, 20],
    )
    book.observe_turn(
        [{"command": "cd /testbed && ls tests/"}],
        [{"extra": {"returncode": 0, "raw_output": "migrations admin\n"}}],
        [21, 22],
    )
    case = next(iter(book.cases.values()))
    assert case["error_signature"].startswith("django.db.utils.OperationalError")
    assert case["closed"] is False


def test_command_not_found_does_not_close_on_ls():
    book = ExperienceBook("unzip-ls")
    book.observe_turn(
        [{"command": "unzip artifact.whl"}],
        [{"extra": {"returncode": 127, "raw_output": "unzip: command not found\n"}}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": "ls"}],
        [{"extra": {"returncode": 0, "raw_output": "artifact.whl README\n"}}],
        [2, 3],
    )
    case = next(iter(book.cases.values()))
    assert case["closed"] is False
    book.observe_turn(
        [{"command": "python -m zipfile -e artifact.whl out"}],
        [{"extra": {"returncode": 0, "raw_output": "extracted\n"}}],
        [4, 5],
    )
    assert next(iter(book.cases.values()))["closed"] is True


def test_task_closes_when_failing_node_is_rerun():
    book = ExperienceBook("task-node")
    book.observe_turn(
        [{"command": "pytest tests/test_models.py"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "FAILED tests/test_models.py::test_roundtrip\nAssertionError: expected 1\n",
        }}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": "python -c pass"}],
        [{"extra": {"returncode": 0, "raw_output": "ok\n"}}],
        [2, 3],
    )
    case = next(iter(book.cases.values()))
    assert case["kind"] == "task"
    assert case["closed"] is False
    book.observe_turn(
        [{"command": "pytest tests/test_other.py"}],
        [{"extra": {"returncode": 0, "raw_output": "1 passed\n"}}],
        [4, 5],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    asked = []
    book.observe_turn(
        [{"command": "pytest tests/test_models.py::test_roundtrip"}],
        [{"extra": {"returncode": 0, "raw_output": "1 passed\n"}}],
        [6, 7],
        judge=lambda candidates: asked.append(candidates) or [],
    )
    case = next(iter(book.cases.values()))
    assert case["closed"] is True
    assert case["close_reason"] == "tests_passed"
    assert asked == []
    hint, _ = book.retrieve()
    assert "later succeeded" not in (hint or "")
    assert "those failures are gone" in (hint or "")


def test_import_ok_requires_same_command_or_python_c_import():
    book = ExperienceBook("import-substring")
    book.observe_turn(
        [{"command": "cd /testbed && python /tmp/repro.py"}],
        [{"extra": {"returncode": 1, "raw_output": "ModuleNotFoundError: No module named 't'\n"}}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": (
            "cd /testbed && python - <<'EOF'\n"
            "p='django/db/models/sql/datastructures.py'\n"
            "print('SELECT t_twomodel')\n"
            "EOF"
        )}],
        [{"extra": {"returncode": 0, "raw_output": "SELECT t_twomodel\n"}}],
        [2, 3],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    book.observe_turn(
        [{"command": "cd /testbed && python tests/runtests.py check_framework --settings=test_sqlite"}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 7 tests in 0.013s\nOK\n"}}],
        [4, 5],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    book.observe_turn(
        [{"command": "cd /testbed && python -c \"import t\""}],
        [{"extra": {"returncode": 0, "raw_output": "\n"}}],
        [6, 7],
    )
    assert next(iter(book.cases.values()))["closed"] is True
    assert next(iter(book.cases.values()))["close_reason"] == "import_ok"


def test_import_ok_settings_flag_does_not_count_as_import():
    book = ExperienceBook("import-settings")
    book.observe_turn(
        [{"command": "python tests/runtests.py translation"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "ModuleNotFoundError: No module named 'test_sqlite'\n",
        }}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": "python tests/runtests.py check_framework.test_translation --settings=test_sqlite"}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 7 tests in 0.013s\nOK\n"}}],
        [2, 3],
    )
    assert next(iter(book.cases.values()))["closed"] is False


def test_tests_do_not_close_on_git_stash_or_method_subset():
    fail_cmd = "python tests/runtests.py migrations"
    fail_out = (
        "FAIL: test_migrate_plan (migrations.test_commands.MigrateTests)\n"
        "AssertionError: boom\n"
        "\nFAILED (failures=1)\n"
    )
    book = ExperienceBook("stash-subset")
    book.observe_turn(
        [{"command": fail_cmd}],
        [{"extra": {"returncode": 1, "raw_output": fail_out}}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": (
            "git stash && python tests/runtests.py "
            "migrations.test_commands.MigrateTests.test_migrate_plan; git stash pop"
        )}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 1 test in 0.01s\nOK\n"}}],
        [2, 3],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    book.observe_turn(
        [{"command": "python tests/runtests.py migrations.test_commands.MigrateTests.test_migrate_fake_initial"}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 1 test in 0.01s\nOK\n"}}],
        [4, 5],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    book.observe_turn(
        [{"command": "python tests/runtests.py migrations"}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 40 tests in 0.20s\nOK\n"}}],
        [6, 7],
    )
    assert next(iter(book.cases.values()))["closed"] is True


def test_piped_grep_rc0_does_not_close_tests():
    fail_cmd = "python tests/runtests.py admin_inlines.tests.TestInlineMedia.test_inline_media_only_inline"
    fail_out = (
        "FAIL: test_inline_media_only_inline (admin_inlines.tests.TestInlineMedia)\n"
        "AssertionError: lists differ\n"
        "\nFAILED (failures=1)\n"
    )
    book = ExperienceBook("grep-pipe")
    book.observe_turn(
        [{"command": fail_cmd}],
        [{"extra": {"returncode": 1, "raw_output": fail_out}}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": fail_cmd + " 2>&1 | grep JS_LISTS | head"}],
        [{"extra": {"returncode": 0, "raw_output": "JS_LISTS ['admin/js/jquery.min.js']\n"}}],
        [2, 3],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    book.observe_turn(
        [{"command": fail_cmd}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 1 test in 0.02s\nOK\n"}}],
        [4, 5],
    )
    assert next(iter(book.cases.values()))["closed"] is True


def test_env_file_error_does_not_close_on_unrelated_success():
    book = ExperienceBook("fnf")
    book.observe_turn(
        [{"command": "python -c 'open(\"/missing\")'"}],
        [{"extra": {"returncode": 1, "raw_output": "FileNotFoundError: [Errno 2] No such file or directory: '/missing'\n"}}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": "ls"}],
        [{"extra": {"returncode": 0, "raw_output": "README\n"}}],
        [2, 3],
    )
    assert next(iter(book.cases.values()))["closed"] is False
    book.observe_turn(
        [{"command": "python -c 'open(\"/missing\")'"}],
        [{"extra": {"returncode": 0, "raw_output": "ok\n"}}],
        [4, 5],
    )
    assert next(iter(book.cases.values()))["closed"] is True


def test_django_unittest_fail_detected_when_pipe_hides_returncode():
    cmd = "cd /testbed && python tests/runtests.py forms_tests.tests.test_media 2>&1 | tail -30"
    output = (
        "FAIL: test_combine_media (forms_tests.tests.test_media.FormsMediaTestCase)\n"
        "----------------------------------------------------------------------\n"
        "AssertionError: lists differ\n"
        "\nFAILED (failures=1)\n"
    )
    sig = extract_signature(0, output, "", cmd)
    assert sig == "failed_tests: forms_tests.tests.test_media.FormsMediaTestCase.test_combine_media"
    book = ExperienceBook("django-pipe")
    events = book.observe_turn(
        [{"command": cmd}],
        [{"extra": {"returncode": 0, "raw_output": output}}],
        [0, 1],
    )
    observed = [event for event in events if event["event_type"] == "error_observed"]
    assert len(observed) == 1
    assert observed[0]["error_signature"].startswith("failed_tests:")
    assert book.cases[observed[0]["error_id"]]["kind"] == "task"
    closed = book.observe_turn(
        [{"command": cmd}],
        [{"extra": {"returncode": 0, "raw_output": output}}],
        [2, 3],
    )
    assert all(event["event_type"] != "case_closed" for event in closed)


def test_django_error_line_and_pytest_piped_are_detected():
    error_out = (
        "ERROR: test_scenarios (defer.test_repro.ReproTests.test_scenarios)\n"
        "NameError: name 'ReverseOneToOneSecondary' is not defined\n"
        "FAILED (errors=1)\n"
    )
    cmd = "cd /testbed && python tests/runtests.py defer.test_repro 2>&1 | tail -20"
    sig = extract_signature(0, error_out, "", cmd)
    assert "defer.test_repro.ReproTests.test_scenarios" in sig
    pytest_out = (
        "FAILED astropy/modeling/tests/test_models.py::TestFittable1DModels::test_bounding_box1D_peak\n"
        "1 failed, 2 passed\n"
    )
    pytest_cmd = "cd /testbed && python -m pytest astropy/modeling/tests/test_models.py -q 2>&1 | tail -3"
    assert extract_signature(0, pytest_out, "", pytest_cmd) == (
        "failed_tests: astropy/modeling/tests/test_models.py::TestFittable1DModels::test_bounding_box1D_peak"
    )


def test_fielddoesnotexist_is_detected_but_source_dump_is_not():
    tb = (
        "Traceback (most recent call last):\n"
        '  File "/testbed/django/db/models/options.py", line 682, in get_field\n'
        "    raise FieldDoesNotExist(\n"
        "django.core.exceptions.FieldDoesNotExist: ReverseOneToOne has no field named 'secondary_field_1'\n"
    )
    assert extract_signature(
        1, tb, "", "cd /testbed && python tests/runtests.py defer"
    ) == "django.core.exceptions.FieldDoesNotExist: ReverseOneToOne has no field named 'secondary_field_1'"
    dump = "from django.core.exceptions import FieldDoesNotExist\n"
    book = ExperienceBook("src-dump")
    events = book.observe_turn(
        [{"command": "cd /testbed && grep -n FieldDoesNotExist django/db/models/options.py"}],
        [{"extra": {"returncode": 0, "raw_output": dump}}],
        [0, 1],
    )
    assert events == []


def test_rc0_python_traceback_on_runtests_is_recorded():
    output = (
        "AttributeError: 'NoneType' object has no attribute 'model'\n"
        "\nFAILED (errors=1)\n"
    )
    cmd = "cd /testbed && python tests/runtests.py defer 2>&1 | tail -8"
    book = ExperienceBook("rc0-tb")
    events = book.observe_turn(
        [{"command": cmd}],
        [{"extra": {"returncode": 0, "raw_output": output}}],
        [0, 1],
    )
    observed = [event for event in events if event["event_type"] == "error_observed"]
    assert observed
    assert "failed_tests:" in observed[0]["error_signature"] or "AttributeError" in observed[0]["error_signature"]


def test_loader_failedtest_defers_to_module_not_found():
    output = (
        "ERROR: bulk_update (unittest.loader._FailedTest.bulk_update)\n"
        "----------------------------------------------------------------------\n"
        "ImportError: Failed to import test module: bulk_update\n"
        "Traceback (most recent call last):\n"
        "ModuleNotFoundError: No module named 'bulk_update'\n"
        "\nFAILED (errors=1, skipped=21)\n"
    )
    cmd = "cd /testbed && python tests/runtests.py bulk_update 2>&1 | tail -40"
    sig = extract_signature(0, output, "", cmd)
    assert sig == "ModuleNotFoundError: No module named 'bulk_update'"
    assert "_FailedTest" not in sig
    book = ExperienceBook("failedtest")
    events = book.observe_turn(
        [{"command": cmd}],
        [{"extra": {"returncode": 0, "raw_output": output}}],
        [0, 1],
    )
    observed = [event for event in events if event["event_type"] == "error_observed"]
    assert observed[0]["error_signature"] == "ModuleNotFoundError: No module named 'bulk_update'"
    assert book.cases[observed[0]["error_id"]]["kind"] == "probe"
    assert all("failed-tests" not in error_id for error_id in book.cases)


def test_unittest_failure_in_saved_log_is_detected():
    output = (
        "ERROR: setUpClass (admin_views.test_multidb.MultiDatabaseTests)\n"
        "Traceback (most recent call last):\n"
        "django.db.utils.OperationalError: database is locked\n"
    )
    book = ExperienceBook("log-dump")
    events = book.observe_turn(
        [{"command": "cd /testbed/tests && sed -n 1,75p /tmp/out.txt"}],
        [{"extra": {"returncode": 0, "raw_output": output}}],
        [0, 1],
    )
    observed = [event for event in events if event["event_type"] == "error_observed"]
    assert observed
    assert "admin_views.test_multidb.MultiDatabaseTests" in observed[0]["error_signature"]


def test_file_level_pytest_covers_failing_node():
    book = ExperienceBook("cover-file")
    book.observe_turn(
        [{"command": "pytest tests/test_models.py::test_roundtrip"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "FAILED tests/test_models.py::test_roundtrip\nAssertionError: expected 1\n",
        }}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": "pytest tests/test_models.py"}],
        [{"extra": {"returncode": 0, "raw_output": "2 passed\n"}}],
        [2, 3],
    )
    assert next(iter(book.cases.values()))["closed"] is True
    assert next(iter(book.cases.values()))["close_reason"] == "tests_passed"


def test_unsent_judge_candidates_can_be_judged_later():
    book = ExperienceBook("cap-later")
    for index, name in enumerate(["alpha", "beta", "gamma", "delta"]):
        book.observe_turn(
            [{"command": f"python -c 'import {name}'"}],
            [{"extra": {
                "returncode": 1,
                "raw_output": f"ModuleNotFoundError: No module named '{name}'\n",
            }}],
            [index * 2, index * 2 + 1],
        )

    class Cap:
        def __init__(self):
            self.calls = 0
            self.max_calls = 1
            self.asked: list[list[str]] = []

        def allow_sweep(self, extra: int = 8) -> None:
            self.max_calls = max(self.max_calls, self.calls + extra)

        def __call__(self, candidates):
            if self.calls >= self.max_calls:
                return []
            self.calls += 1
            self.asked.append([item["error_id"] for item in candidates])
            return [
                {"error_id": item["error_id"], "decision": "unrelated", "confidence": 0.9, "reason": "x"}
                for item in candidates
            ]

    cap = Cap()
    book.observe_turn(
        [{"command": "python tests/runtests.py foo"}],
        [{"extra": {"returncode": 0, "raw_output": "Ran 1 test in 0.01s\nOK\n"}}],
        [8, 9],
        judge=cap,
    )
    assert cap.calls == 1
    assert len(cap.asked[0]) == 3
    assert sum(1 for case in book.cases.values() if case.get("closed")) == 0
    book.finish(
        "python tests/runtests.py foo",
        "Ran 1 test in 0.01s\nOK\n",
        [10, 11],
        judge=cap,
        stale_probes=False,
    )
    assert cap.calls == 2
    assert len(cap.asked[1]) == 1
    assert cap.asked[1][0] not in cap.asked[0]


def test_finish_stales_one_shot_probes_not_tasks():
    book = ExperienceBook("stale")
    book.observe_turn(
        [{"command": "python /tmp/probe.py"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "AttributeError: type object 'X' has no attribute 'cols'\n",
        }}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": "pytest tests/test_models.py"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "FAILED tests/test_models.py::test_roundtrip\nAssertionError: expected 1\n",
        }}],
        [2, 3],
    )
    events = book.finish("", "", [4, 5], stale_probes=True)
    probe = next(case for case in book.cases.values() if case["kind"] == "probe")
    task = next(case for case in book.cases.values() if case["kind"] == "task")
    assert probe["closed"] is True
    assert probe["close_reason"] == "stale_probe"
    assert task["closed"] is False
    assert any(event["outcome"] == "stale" for event in events)
    hint, _ = book.retrieve()
    assert "not a verified fix" in (hint or "")
    book.observe_turn(
        [{"command": "python /tmp/probe.py"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "AttributeError: type object 'X' has no attribute 'cols'\n",
        }}],
        [6, 7],
    )
    assert next(case for case in book.cases.values() if case["kind"] == "probe")["closed"] is False


def test_finish_does_not_stale_repeated_probes():
    book = ExperienceBook("repeat-probe")
    fail = {
        "command": "python /tmp/probe.py",
        "output": "AttributeError: type object 'X' has no attribute 'cols'\n",
    }
    book.observe_turn(
        [{"command": fail["command"]}],
        [{"extra": {"returncode": 1, "raw_output": fail["output"]}}],
        [0, 1],
    )
    book.observe_turn(
        [{"command": fail["command"]}],
        [{"extra": {"returncode": 1, "raw_output": fail["output"]}}],
        [2, 3],
    )
    book.finish("", "", [4, 5], stale_probes=True)
    assert next(iter(book.cases.values()))["closed"] is False


def test_mark_stale_probes_waits_until_outside_recent_turns():
    book = ExperienceBook("early-stale")
    book.observe_turn(
        [{"command": "python /tmp/probe.py"}],
        [{"extra": {
            "returncode": 1,
            "raw_output": "AttributeError: type object 'X' has no attribute 'cols'\n",
        }}],
        [2, 3],
    )
    messages = [
        {"role": "system"}, {"role": "user"},
        {"role": "assistant"}, {"role": "tool"},
        {"role": "assistant"}, {"role": "tool"},
    ]
    assert book.mark_stale_probes(messages, keep_recent_turns=2) == []
    assert next(iter(book.cases.values()))["closed"] is False
    messages.extend([{"role": "assistant"}, {"role": "tool"}, {"role": "assistant"}])
    events = book.mark_stale_probes(messages, keep_recent_turns=2)
    assert events and events[0]["outcome"] == "stale"
    assert next(iter(book.cases.values()))["close_reason"] == "stale_probe"


def test_query_stales_old_one_shot_probe(tmp_path: Path):
    saved, queries = _agent(
        tmp_path / "stale-query.traj.json",
        ["probe", "continue", "continue", "continue"],
        instance_id="stale-query",
    )
    case = next(iter(saved["experience"]["cases"].values()))
    assert case["closed"] is True
    assert case["close_reason"] == "stale_probe"
    assert any(
        event["event_type"] == "case_closed" and event.get("outcome") == "stale"
        for event in saved["component_events"]
    )
    assert any("not a verified fix" in (message.get("content") or "") for query in queries for message in query)
