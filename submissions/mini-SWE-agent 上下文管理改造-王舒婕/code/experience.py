"""Intra-instance experience book for mini-SWE-agent (member 2).

Only the current Agent instance may read or write this state. Do not load
evaluation-dataset.json, official reports, or other instances' trajectories.
"""

from __future__ import annotations

import re
from copy import deepcopy

SCHEMA_VERSION = 1
HINT_CHAR_LIMIT = 800
HINT_CASE_LIMIT = 3
SOLUTION_CHAR_LIMIT = 160
SUMMARY_CHAR_LIMIT = 240
FAILING_OUTPUT_CHAR_LIMIT = 1800
JUDGE_CANDIDATE_LIMIT = 3
JUDGE_CONFIDENCE_MIN = 0.8
UNRELATED_JUDGE_LIMIT = 1
HINT_SPEND_LIMIT = 0.35
EDIT_STREAK_HINT = 3
SUBMIT_ADVISE_SPEND = 0.35
SUBMIT_FORCE_SPEND = 0.42

_PYTHON_EXC = re.compile(
    r"^[ \t]*(?:E[ \t]+)?([A-Za-z_][\w.]*(?:Error|Exception|Exit|Warning|DoesNotExist)|KeyboardInterrupt): (.*)$",
    re.MULTILINE,
)
_NO_MODULE = re.compile(r"No module named ['\"]?([\w.]+)")
_CMD_NOT_FOUND = re.compile(
    r"(?:bash: |zsh: |sh: )?(?:line \d+: )?([^\s:]+):\s*(?:command not found|not found)"
)
_PERMISSION = re.compile(r"Permission denied")
_FAILED_TEST = re.compile(r"^(FAILED|ERROR)\s+(\S+)", re.MULTILINE)
_PYTEST_NODE = re.compile(r"^(FAILED|ERROR)\s+(\S+\.py\S*|\S+::\S+)", re.MULTILINE)
_UNITTEST_NODE = re.compile(r"^(FAIL|ERROR):\s+(\S+)\s+\(([^)]+)\)", re.MULTILINE)
_DJANGO_FAILED_LINE = re.compile(r"^FAILED \((?:errors|failures)=\d+", re.MULTILINE)
_CD_AND = re.compile(
    r"^(?:cd\s+(?:'[^']+'|\"[^\"]+\"|\S+)\s*&&\s*)+",
    re.IGNORECASE,
)
_DJANGO_FAIL_SUMMARY = re.compile(r"^\((?:errors|failures)=\d+", re.IGNORECASE)
_FILE_LINE = re.compile(r'File "[^"]+", line \d+')
_HEX = re.compile(r"0x[0-9a-fA-F]+")
_LINE_NO = re.compile(r"\bline \d+\b")
_ABS_UNIX = re.compile(r"(?:/[\w.+-]+)+")
_ABS_WIN = re.compile(r"[A-Za-z]:\\[\w.\\+-]+")
_PY_FILE = re.compile(r"[\w./\\-]+\.py")
_TEST_CMD = re.compile(
    r"(?:^|[/\s])(?:pytest|py\.test|unittest|nosetests|tox)\b|runtests\.py|manage\.py\s+test",
    re.IGNORECASE,
)
_PYTHON_C = re.compile(
    r"""(?:^|[\s;&])python[0-9.]*\s+-c\s+(?:'''(.*?)'''|\"\"\"(.*?)\"\"\"|'([^']*)'|\"([^\"]*)\")""",
    re.IGNORECASE | re.DOTALL,
)
_IMPORT_STMT = re.compile(
    r"^(?:from\s+([\w.]+)\s+import\s+([\w*,.\s]+)|import\s+([\w.]+(?:\s*,\s*[\w.]+)*(?:\s+as\s+\w+)?))",
    re.MULTILINE,
)
_FILTER_PIPE = re.compile(
    r"\|\s*(?:grep|egrep|fgrep|rg|tail|head|sed|awk|cut)\b",
    re.IGNORECASE,
)
_DISCARD_PATCH = re.compile(
    r"(?:^|[;&\n]|&&)\s*git\s+"
    r"(?:stash(?!\s+(?:pop|apply|drop|list|show|branch))\b"
    r"|restore\b"
    r"|reset\s+--hard\b"
    r"|checkout\s+(?:-f\b|--\b)"
    r"|clean\s+-[^\s]*f)",
    re.IGNORECASE,
)
_RUNNER_BASES = {"runtests.py", "manage.py", "pytest", "py.test", "unittest", "nosetests", "tox"}
_SELECTOR_SKIP = {
    "python", "python3", "pypy", "pypy3", "sudo", "env", "bash", "sh",
    "pytest", "py.test", "unittest", "nosetests", "tox", "-m", "test",
}
_ENV_EXC = {
    "ImportError",
    "ModuleNotFoundError",
    "FileNotFoundError",
    "NotADirectoryError",
    "PermissionError",
    "OSError",
}
_PRODUCT_EXC = {
    "AssertionError",
    "ValueError",
    "TypeError",
    "AttributeError",
    "NameError",
    "RuntimeError",
    "KeyError",
    "IndexError",
    "LookupError",
    "DoesNotExist",
}
_IGNORE_STEMS = {
    "ls",
    "cat",
    "grep",
    "egrep",
    "fgrep",
    "sed",
    "awk",
    "head",
    "tail",
    "find",
    "echo",
    "pwd",
    "which",
    "type",
    "file",
    "less",
    "more",
    "cut",
    "wc",
    "mkdir",
    "rm",
    "cp",
    "mv",
    "touch",
    "chmod",
    "ln",
    "dirname",
    "basename",
    "printf",
    "tee",
    "sort",
    "uniq",
    "tr",
    "xargs",
    "stat",
    "readlink",
    "true",
    "false",
    "test",
    "[",
}
_TOKEN_STOP = {"sudo", "env", "cd", "python", "python3", "pypy", "pypy3", "and", "or"}
_PYTHON_STEMS = {"python", "python3", "pypy", "pypy3"}


def brief(value: object, limit: int) -> str:
    if isinstance(value, (list, tuple)):
        value = " | ".join(item for item in value if isinstance(item, str))
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def payload_command(command: str) -> str:
    text = (command or "").strip()
    while True:
        stripped = _CD_AND.sub("", text, count=1).lstrip()
        if stripped == text:
            return text
        text = stripped


def command_stem(command: str) -> str:
    parts = payload_command(command).split()
    if not parts:
        return ""
    token = parts[0]
    if token in {"sudo", "env"} and len(parts) > 1:
        token = parts[1]
    return token.rsplit("/", 1)[-1]


def normalize_signature(text: str) -> str:
    text = _FILE_LINE.sub("", text)
    text = _LINE_NO.sub("", text)
    text = _HEX.sub("0x", text)
    text = _ABS_UNIX.sub(lambda match: match.group(0).rsplit("/", 1)[-1], text)
    text = _ABS_WIN.sub(lambda match: match.group(0).rsplit("\\", 1)[-1], text)
    return " ".join(text.split())


def normalized_command(command: str) -> str:
    return " ".join((command or "").split())


def same_command(current: str, previous: str) -> bool:
    return bool(current) and bool(previous) and normalized_command(current) == normalized_command(previous)


def core_command(command: str) -> str:
    return " ".join(payload_command(command).split("|", 1)[0].split())


def same_core_command(current: str, previous: str) -> bool:
    left, right = core_command(current), core_command(previous)
    return bool(left) and left == right


def output_has_test_verdict(output: str) -> bool:
    text = output or ""
    return bool(re.search(r"^(OK|FAILED)\b|Ran \d+ tests?|\d+ passed", text, re.MULTILINE | re.IGNORECASE))


def _is_test_node(node: str) -> bool:
    if not node or node.startswith("(") or _DJANGO_FAIL_SUMMARY.match(node):
        return False
    if "_FailedTest" in node:
        return False
    if "::" in node or ".py" in node.lower():
        return True
    return bool("." in node and re.fullmatch(r"[A-Za-z_][\w.]*", node))


def _test_nodes(output: str) -> list[str]:
    nodes: list[str] = []
    seen: set[str] = set()

    def add(node: str) -> bool:
        node = (node or "").strip().rstrip(":")
        if not _is_test_node(node) or node in seen:
            return False
        seen.add(node)
        nodes.append(node)
        return len(nodes) >= 3

    text = output or ""
    for match in _PYTEST_NODE.finditer(text):
        if add(match.group(2)):
            return nodes
    for match in _UNITTEST_NODE.finditer(text):
        method = (match.group(2) or "").strip()
        qualified = (match.group(3) or "").strip()
        if qualified.endswith("." + method) or qualified == method:
            node = qualified
        elif qualified:
            node = f"{qualified}.{method}" if method else qualified
        else:
            node = method
        if add(node):
            return nodes
    for match in _FAILED_TEST.finditer(text):
        if add(match.group(2)):
            return nodes
    return nodes


def looks_like_test_command(command: str) -> bool:
    return bool(_TEST_CMD.search(payload_command(command)))


def command_output_filtered(command: str) -> bool:
    """True when stdout is piped through grep/tail/head/sed, which can hide FAIL."""
    return bool(_FILTER_PIPE.search(payload_command(command)))


def command_discards_patch(command: str) -> bool:
    """True when the command stashes/restores/resets away the working tree before tests."""
    return bool(_DISCARD_PATCH.search(payload_command(command)))


def python_c_imported_names(command: str) -> set[str]:
    names: set[str] = set()
    payload = payload_command(command)
    for match in _PYTHON_C.finditer(payload):
        code = next((group for group in match.groups() if group is not None), "") or ""
        for stmt in _IMPORT_STMT.finditer(code.replace(";", "\n")):
            if stmt.group(1) is not None:
                base = stmt.group(1)
                names.add(base)
                for part in (stmt.group(2) or "").split(","):
                    token = part.strip().split()[0] if part.strip() else ""
                    if token and token != "*":
                        names.add(f"{base}.{token}")
            else:
                for part in (stmt.group(3) or "").split(","):
                    token = part.strip().split()[0] if part.strip() else ""
                    if token:
                        names.add(token)
    return names


def python_c_imports_module(command: str, module: str) -> bool:
    if not module:
        return False
    return any(name == module or name.startswith(module + ".") for name in python_c_imported_names(command))


def _norm_selector(value: str) -> str:
    text = (value or "").strip().strip("/")
    text = text.replace("\\", "/").replace("::", ".")
    text = re.sub(r"\.py(?=\.|$)", "", text, flags=re.IGNORECASE)
    return text.replace("/", ".")


def selector_covers(selector: str, node: str) -> bool:
    """True if `selector` is the node or its immediate parent (class/file), not a package."""
    sel, nod = _norm_selector(selector), _norm_selector(node)
    if not sel or not nod:
        return False
    if sel == nod:
        return True
    if not nod.startswith(sel + "."):
        return False
    return "." not in nod[len(sel) + 1 :]


def command_has_exact_node(command: str, node: str) -> bool:
    """True when the command names this node, not a parent class/file/module."""
    if not node or node == "unittest-failed":
        return False
    for selector in test_selectors(command):
        if _norm_selector(selector) == _norm_selector(node):
            return True
    return False


def test_selectors(command: str) -> list[str]:
    payload = payload_command(command).split("|", 1)[0]
    selectors: list[str] = []
    for segment in re.split(r"\s*(?:&&|;)\s*", payload):
        if not segment.strip():
            continue
        if not looks_like_test_command(segment) and command_stem(segment) not in {"pytest", "py.test"}:
            continue
        for raw in segment.replace("`", " ").split():
            token = raw.strip().strip("\"'")
            if not token or token in _SELECTOR_SKIP or token.startswith("-") or token == "2>&1":
                continue
            base = token.replace("\\", "/").rsplit("/", 1)[-1].lower()
            if base in _RUNNER_BASES or base.startswith("python"):
                continue
            selectors.append(token)
    return selectors


def command_covers_nodes(command: str, nodes: list[str]) -> bool:
    selectors = test_selectors(command)
    if not selectors or not nodes:
        return False
    return all(any(selector_covers(selector, node) for selector in selectors) for node in nodes)


def command_ran_code(command: str) -> bool:
    payload = payload_command(command)
    if looks_like_test_command(command):
        return True
    stem = command_stem(command)
    if stem in _PYTHON_STEMS or stem in {"pytest", "py.test"}:
        return True
    return "runtests.py" in payload or "manage.py" in payload


def output_looks_failed(output: str, command: str) -> bool:
    text = output or ""
    ran = command_ran_code(command)
    if _test_nodes(text) or _UNITTEST_NODE.search(text) or _PYTEST_NODE.search(text):
        return True
    if _DJANGO_FAILED_LINE.search(text) and ran:
        return True
    if list(_PYTHON_EXC.finditer(text)) and "Traceback (most recent call last)" in text:
        return True
    if not ran:
        return False
    if list(_PYTHON_EXC.finditer(text)):
        return True
    if _NO_MODULE.search(text) or _CMD_NOT_FOUND.search(text):
        return True
    return False


def observation_failed(
    returncode: int | None,
    raw_output: str,
    exception_info: str,
    command: str,
) -> bool:
    if returncode not in (0, None) or bool(exception_info):
        return True
    return output_looks_failed(raw_output, command)


def exception_name(signature: str) -> str:
    return (signature or "").split(":", 1)[0].rsplit(".", 1)[-1]


def extract_signature(returncode: int | None, raw_output: str, exception_info: str, command: str) -> str | None:
    text = "\n".join(part for part in (raw_output or "", exception_info or "") if part)
    nodes = _test_nodes(text)
    if nodes:
        return "failed_tests: " + ", ".join(nodes)
    matches = list(_PYTHON_EXC.finditer(text))
    if matches:
        name, rest = matches[-1].group(1), matches[-1].group(2)
        if exception_name(name) == "UnicodeDecodeError" and not (
            _UNITTEST_NODE.search(text) or _PYTEST_NODE.search(text) or _DJANGO_FAILED_LINE.search(text)
        ):
            return None
        return f"{name}: {normalize_signature(rest)}"
    module = _NO_MODULE.search(text)
    if module:
        return f"No module named {module.group(1)}"
    missing = _CMD_NOT_FOUND.search(text)
    if missing:
        return f"{missing.group(1)}: command not found"
    if _PERMISSION.search(text):
        return "Permission denied"
    if _DJANGO_FAILED_LINE.search(text) and command_ran_code(command):
        return "failed_tests: unittest-failed"
    if returncode not in (0, None):
        stem = command_stem(command)
        if not stem or stem == "cd" or stem in _IGNORE_STEMS:
            return None
        return f"nonzero_exit:{stem}"
    return None


def is_env_signature(signature: str) -> bool:
    signature = signature or ""
    name = exception_name(signature)
    if name in _ENV_EXC:
        return True
    if signature.startswith("No module named "):
        return True
    if signature.endswith(": command not found") or signature == "Permission denied":
        return True
    if signature.startswith("nonzero_exit:"):
        return True
    return False


def is_ad_hoc_repro(command: str) -> bool:
    """Agent-written /tmp scripts and python -c are not official tests."""
    if looks_like_test_command(command):
        return False
    payload = payload_command(command)
    if _PYTHON_C.search(payload):
        return True
    normalized = payload.replace("\\", "/")
    if "/tmp/" in normalized:
        return True
    if "test_repro" in normalized or "test_fix.py" in normalized:
        return True
    return False


def original_error_present(signature: str, output: str, failing_output: str = "") -> bool:
    """True when the original exception class still appears in a later output."""
    text = output or ""
    signature = signature or ""
    name = ""
    if signature and not signature.startswith("failed_tests:"):
        name = exception_name(signature)
        if name not in _PRODUCT_EXC:
            name = ""
    if not name:
        matches = list(_PYTHON_EXC.finditer(failing_output or ""))
        if matches:
            candidate = exception_name(matches[-1].group(1))
            if candidate in _PRODUCT_EXC:
                name = candidate
    return bool(name) and name in text


def classify_kind(signature: str, command: str, output: str) -> str:
    if signature.startswith("failed_tests:"):
        return "task"
    name = exception_name(signature)
    if name in _PRODUCT_EXC:
        if looks_like_test_command(command) or _test_nodes(output or ""):
            return "task"
        return "probe"
    if is_env_signature(signature) or _PYTHON_EXC.match(signature):
        return "probe"
    if looks_like_test_command(command) or _test_nodes(output or ""):
        return "task"
    return "probe"


def make_error_id(signature: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", signature.lower()).strip("-")
    return (slug[:80] or "error")


def py_files(command: str) -> set[str]:
    return {match.group(0).replace("\\", "/").rsplit("/", 1)[-1] for match in _PY_FILE.finditer(command or "")}


def payload_tokens(command: str) -> set[str]:
    tokens: set[str] = set()
    for part in payload_command(command).replace("'", " ").replace('"', " ").split():
        if part.startswith("-") or part.lower() in _TOKEN_STOP:
            continue
        base = part.replace("\\", "/").rsplit("/", 1)[-1].strip(".,;:")
        if len(base) >= 3:
            tokens.add(base.lower())
    return tokens


def commands_related(current: str, previous: str) -> bool:
    if not current or not previous:
        return False
    if same_command(current, previous):
        return True
    left, right = payload_tokens(current), payload_tokens(previous)
    return bool(left and right and left & right)


def is_env_probe(signature: str) -> bool:
    name = exception_name(signature)
    return (
        name in _ENV_EXC
        or signature.startswith("No module named ")
        or signature.endswith(": command not found")
        or signature == "Permission denied"
    )


def missing_module_name(signature: str) -> str | None:
    if signature.startswith("No module named "):
        return signature[len("No module named "):].strip().strip("'\"")
    name = exception_name(signature)
    if name not in {"ModuleNotFoundError", "ImportError"}:
        return None
    match = _NO_MODULE.search(signature)
    return match.group(1) if match else None


def missing_module_resolved(signature: str, command: str, output: str, same: bool) -> bool:
    """Close ModuleNotFoundError only on the same core command or `python -c "import <module>"`."""
    module = missing_module_name(signature)
    if module is None:
        return True
    text = output or ""
    if "No module named" in text or "ModuleNotFoundError" in text:
        return False
    if same:
        return True
    return python_c_imports_module(command, module)


def failing_test_nodes(signature: str) -> list[str]:
    if not signature.startswith("failed_tests:"):
        return []
    return [part.strip() for part in signature.split(":", 1)[1].split(",") if part.strip()]


def task_resolved(
    signature: str,
    command: str,
    output: str,
    failing_command: str,
    failing_output: str = "",
) -> bool:
    """Cheap auto-close for tests: same core, or the original node/class, with a visible pass."""
    nodes = failing_test_nodes(signature)
    if any(node == "unittest-failed" for node in nodes) or signature.rstrip().endswith("unittest-failed"):
        return False
    if is_ad_hoc_repro(command) or is_ad_hoc_repro(failing_command):
        return False
    if output_looks_failed(output, command):
        return False
    if original_error_present(signature, output, failing_output):
        return False
    if command_discards_patch(command):
        return False
    if not output_has_test_verdict(output):
        return False
    still_failed = set(_test_nodes(output))
    if any(node in still_failed for node in nodes):
        return False
    same = same_core_command(command, failing_command)
    covering = bool(nodes) and command_covers_nodes(command, nodes)
    if not (same or covering):
        return False
    return True


def command_not_found_resolved(signature: str, command: str, failing_command: str) -> bool:
    if same_core_command(command, failing_command):
        return True
    stem = command_stem(command)
    if stem in _IGNORE_STEMS:
        return False
    missing = signature.split(":", 1)[0].strip()
    if stem == missing:
        return True
    return commands_related(command, failing_command)


def clip_failing_output(text: str, limit: int = FAILING_OUTPUT_CHAR_LIMIT) -> str:
    text = text or ""
    return text if len(text) <= limit else text[-limit:]


def looks_like_source_edit(command: str) -> bool:
    """True for cat/grep/git/edit-style commands that should not trigger the judge."""
    if looks_like_test_command(command):
        return False
    stem = command_stem(command)
    if stem in _IGNORE_STEMS:
        return True
    if stem == "git":
        return True
    payload = payload_command(command)
    if _PYTHON_C.search(payload) and "import " not in payload.lower():
        return True
    return False


def is_judge_candidate(case: dict, command: str, output: str = "") -> bool:
    """Verifier gate: drop env/ad-hoc/edit/grep and anything that is not the original node."""
    if command_discards_patch(command) or looks_like_source_edit(command):
        return False
    if is_ad_hoc_repro(command):
        return False
    if command_output_filtered(command) and not output_has_test_verdict(output):
        return False
    signature = case.get("error_signature") or ""
    if is_env_signature(signature) or signature.startswith("nonzero_exit:"):
        return False
    if "No module named" in signature or signature.endswith(": command not found"):
        return False
    nodes = failing_test_nodes(signature)
    if any(node == "unittest-failed" for node in nodes) or signature.rstrip().endswith("unittest-failed"):
        return False
    failing = case.get("failing_command") or ""
    if nodes:
        if not looks_like_test_command(command):
            return False
        return all(command_has_exact_node(command, node) for node in nodes)
    if case.get("kind") == "task":
        return looks_like_test_command(command) and same_core_command(command, failing)
    return same_core_command(command, failing)


def candidate_priority(item: dict) -> tuple:
    """Prefer failing tests, then missing imports, then other probes."""
    signature = item.get("error_signature") or ""
    if item.get("kind") == "task" or failing_test_nodes(signature):
        return (0,)
    if missing_module_name(signature):
        return (1,)
    return (2,)


def last_success_from_messages(messages: list) -> tuple[str, str, list[int]]:
    """Last rc=0 command that does not look failed, preferring a test command."""
    last_any = ("", "", [0, 0])
    last_test = ("", "", [0, 0])
    index = 0
    while index < len(messages):
        message = messages[index]
        if message.get("role") != "assistant":
            index += 1
            continue
        actions = list((message.get("extra") or {}).get("actions") or [])
        cursor = index + 1
        extra_index = 0
        extras: list[dict] = []
        while cursor < len(messages) and messages[cursor].get("role") == "tool":
            extra = messages[cursor].get("extra") or {}
            extras.append(extra)
            if extra_index >= len(actions):
                actions.append({"command": extra.get("command") or ""})
            extra_index += 1
            cursor += 1
        message_range = [index, max(index, cursor - 1)]
        for action, extra in zip(actions, extras):
            command = action.get("command") or ""
            raw = extra.get("raw_output") or extra.get("output") or ""
            if extra.get("returncode") != 0 or output_looks_failed(raw, command):
                continue
            if command_discards_patch(command):
                continue
            last_any = (command, raw, message_range)
            if looks_like_test_command(command):
                last_test = (command, raw, message_range)
        index = cursor if cursor > index + 1 else index + 1
    return last_test if last_test[0] else last_any


def should_hint_on_first(signature: str) -> bool:
    return not signature.startswith("nonzero_exit:")


def recent_assistant_start(messages: list, keep_recent_turns: int = 2) -> int:
    """First index of the protected recent assistant window (same rule as eviction)."""
    assistants = [index for index, message in enumerate(messages or []) if message.get("role") == "assistant"]
    if not assistants:
        return 0
    return assistants[max(0, len(assistants) - max(1, keep_recent_turns))]


def make_event(
    *,
    instance_id: str,
    event_type: str,
    error_id: str,
    message_range: list[int],
    error_signature: str | None = None,
    attempted_solution: str | None = None,
    outcome: str | None = None,
    closed: bool = False,
    summary: str | None = None,
    retrieval_hits: list | None = None,
    close_reason: str | None = None,
) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "instance_id": instance_id,
        "error_id": error_id,
        "event_type": event_type,
        "message_range": list(message_range),
        "error_signature": error_signature,
        "attempted_solution": attempted_solution,
        "outcome": outcome,
        "closed": closed,
        "summary": summary,
        "retrieval_hits": list(retrieval_hits or []),
        "close_reason": close_reason,
    }


class ExperienceBook:
    """Per-agent, per-instance error notebook. Empty until this run observes failures."""

    def __init__(self, instance_id: str = ""):
        self.instance_id = instance_id
        self.cases: dict[str, dict] = {}
        self.pending_hints: list[str] = []
        self._judged: set[tuple[str, str]] = set()
        self._hinted: set[str] = set()
        self._unrelated: dict[str, int] = {}
        self._source_edit_streak = 0
        self._source_edit_hinted = False

    def reset(self, instance_id: str = "") -> None:
        self.instance_id = instance_id or self.instance_id
        self.cases.clear()
        self.pending_hints.clear()
        self._judged.clear()
        self._hinted.clear()
        self._unrelated.clear()
        self._source_edit_streak = 0
        self._source_edit_hinted = False

    def snapshot(self) -> dict:
        return {"cases": deepcopy(self.cases)}

    def submit_context(self, spent: float = 0.0) -> dict:
        nodes: list[str] = []
        for case in self.cases.values():
            signature = case.get("error_signature") or ""
            if case.get("kind") == "task" or failing_test_nodes(signature):
                nodes.extend(failing_test_nodes(signature) or [signature])
        return {
            "spent": float(spent or 0.0),
            "open_tasks": any(
                not case.get("closed")
                and (
                    case.get("kind") == "task"
                    or failing_test_nodes(case.get("error_signature") or "")
                )
                for case in self.cases.values()
            ),
            "nodes": nodes[:5],
            "edit_streak": self._source_edit_streak,
            "has_local_pass": any(
                case.get("close_reason") in {"tests_passed", "model_fixed"}
                for case in self.cases.values()
            ),
        }

    def _queue_hint(self, error_id: str, *, force: bool = False) -> None:
        if not force and error_id in self._hinted:
            return
        if error_id not in self.pending_hints:
            self.pending_hints.append(error_id)
        self._hinted.add(error_id)

    def observe_turn(
        self,
        actions: list[dict],
        observations: list[dict],
        message_range: list[int],
        judge=None,
    ) -> list[dict]:
        events: list[dict] = []
        observed_ids: set[str] = set()
        pairs = list(zip(actions, observations))
        for action, observation in pairs:
            extra = observation.get("extra") or {}
            returncode = extra.get("returncode")
            raw = extra.get("raw_output") or ""
            exception_info = extra.get("exception_info") or ""
            command = action.get("command") or ""
            failed = observation_failed(returncode, raw, exception_info, command)
            if not failed:
                continue
            signature = extract_signature(returncode, raw, exception_info, command)
            if not signature:
                continue
            error_id = make_error_id(signature)
            observed_ids.add(error_id)
            case = self.cases.get(error_id)
            solution = brief(command, SOLUTION_CHAR_LIMIT)
            if case is None:
                case = {
                    "error_id": error_id,
                    "error_signature": signature,
                    "kind": classify_kind(signature, command, raw),
                    "closed": False,
                    "message_range": list(message_range),
                    "attempted_solution": solution,
                    "commands": [command],
                    "observation_count": 1,
                    "failing_command": command,
                    "failing_output": clip_failing_output(raw),
                    "summary": None,
                    "close_reason": None,
                    "success_command": None,
                }
                self.cases[error_id] = case
                if should_hint_on_first(signature):
                    self._queue_hint(error_id)
            else:
                case["closed"] = False
                case["close_reason"] = None
                case["success_command"] = None
                case["observation_count"] = int(case.get("observation_count") or 0) + 1
                case["failing_command"] = command
                case["failing_output"] = clip_failing_output(raw)
                start = (case.get("message_range") or message_range)[0]
                case["message_range"] = [start, message_range[-1]]
                if command not in case["commands"]:
                    case["commands"].append(command)
                self._judged = {key for key in self._judged if key[0] != error_id}
            events.append(
                make_event(
                    instance_id=self.instance_id,
                    event_type="error_observed",
                    error_id=error_id,
                    message_range=message_range,
                    error_signature=signature,
                    attempted_solution=case["attempted_solution"],
                    closed=False,
                )
            )
        candidates: list[dict] = []
        open_tasks = any(
            not case.get("closed") and (case.get("kind") == "task" or failing_test_nodes(case.get("error_signature") or ""))
            for case in self.cases.values()
        )
        edited = False
        for action, observation in pairs:
            extra = observation.get("extra") or {}
            raw = extra.get("raw_output") or ""
            command = action.get("command") or ""
            if looks_like_source_edit(command) and open_tasks:
                edited = True
            if extra.get("returncode") != 0 or output_looks_failed(raw, command):
                continue
            events.extend(self._close_from_success(command, raw, observed_ids, message_range))
            if judge:
                candidates.extend(self._judge_candidates(command, raw, observed_ids, message_range))
        if edited:
            self._source_edit_streak += 1
        elif pairs:
            self._source_edit_streak = 0
        if judge and candidates:
            events.extend(self._judge_batch(candidates, message_range, judge, mark_limit=JUDGE_CANDIDATE_LIMIT))
        return events

    def finish(
        self,
        command: str = "",
        output: str = "",
        message_range: list[int] | None = None,
        judge=None,
        *,
        stale_probes: bool = False,
    ) -> list[dict]:
        """Submit/stop sweep: cheap-close leftover covering tests, judge the rest, optionally stale probes."""
        events: list[dict] = []
        rng = list(message_range or [0, 0])
        if command and not output_looks_failed(output, command):
            events.extend(self._close_from_success(command, output, set(), rng))
        if judge and command and not output_looks_failed(output, command):
            if hasattr(judge, "allow_sweep"):
                judge.allow_sweep()
            leftover = self._judge_candidates(command, output, set(), rng)
            events.extend(self._judge_batch(leftover, rng, judge, mark_limit=None))
        if stale_probes:
            events.extend(self.mark_stale_probes(require_outside_recent=False))
        return events

    def mark_stale_probes(
        self,
        messages: list | None = None,
        keep_recent_turns: int = 2,
        *,
        require_outside_recent: bool = True,
    ) -> list[dict]:
        """Mark one-shot env probes stale once they fall out of the protected recent turns."""
        events: list[dict] = []
        recent_start = recent_assistant_start(messages or [], keep_recent_turns) if require_outside_recent else 0
        for error_id, case in self.cases.items():
            if case.get("closed"):
                continue
            signature = case.get("error_signature") or ""
            if case.get("kind") == "task" or failing_test_nodes(signature):
                continue
            if not is_env_signature(signature):
                continue
            if int(case.get("observation_count") or 1) > 1:
                continue
            end = (case.get("message_range") or [0, 0])[-1]
            if require_outside_recent and end >= recent_start:
                continue
            case["closed"] = True
            case["close_reason"] = "stale_probe"
            case["summary"] = "not seen again; not a verified fix"
            if error_id in self.pending_hints:
                self.pending_hints.remove(error_id)
            events.append(
                make_event(
                    instance_id=self.instance_id,
                    event_type="case_closed",
                    error_id=error_id,
                    message_range=list(case.get("message_range") or [0, end]),
                    error_signature=signature,
                    attempted_solution=case.get("attempted_solution"),
                    outcome="stale",
                    closed=True,
                    summary=case["summary"],
                    close_reason="stale_probe",
                )
            )
        return events

    def _close_from_success(
        self,
        command: str,
        output: str,
        skip_ids: set[str],
        message_range: list[int] | None = None,
    ) -> list[dict]:
        events: list[dict] = []
        success_end = (message_range or [0, 0])[-1]
        for error_id, case in list(self.cases.items()):
            if error_id in skip_ids or case.get("closed"):
                continue
            if (case.get("message_range") or [0, 0])[-1] > success_end:
                continue
            signature = case["error_signature"]
            if signature and signature in (output or ""):
                continue
            failing = case.get("failing_command") or ""
            same = same_core_command(command, failing)
            kind = case.get("kind") or "probe"
            reason = None
            if kind == "task":
                if not task_resolved(
                    signature, command, output, failing, case.get("failing_output") or "",
                ):
                    continue
                reason = "tests_passed"
            elif missing_module_name(signature):
                if not missing_module_resolved(signature, command, output, same):
                    continue
                reason = "import_ok"
            elif signature.endswith(": command not found"):
                if not command_not_found_resolved(signature, command, failing):
                    continue
                reason = "alternative" if not same else "same_command"
            else:
                if not same:
                    continue
                reason = "same_command"
            summary = {
                "same_command": "same command returned 0",
                "import_ok": "import succeeded",
                "alternative": f"used `{brief(command, SOLUTION_CHAR_LIMIT)}` instead",
                "tests_passed": "tests returned 0",
                "model_fixed": "local node passed, hidden tests unknown",
            }[reason]
            case["closed"] = True
            case["summary"] = summary
            case["close_reason"] = reason
            case["success_command"] = command
            self._queue_hint(error_id, force=True)
            events.append(
                make_event(
                    instance_id=self.instance_id,
                    event_type="case_closed",
                    error_id=error_id,
                    message_range=list(case["message_range"]),
                    error_signature=signature,
                    attempted_solution=case.get("attempted_solution"),
                    outcome="resolved",
                    closed=True,
                    summary=summary,
                    close_reason=reason,
                )
            )
        return events

    def _judge_candidates(
        self,
        command: str,
        output: str,
        skip_ids: set[str],
        message_range: list[int] | None = None,
    ) -> list[dict]:
        items: list[dict] = []
        core = core_command(command)
        success_end = (message_range or [0, 0])[-1]
        for error_id, case in self.cases.items():
            if error_id in skip_ids or case.get("closed"):
                continue
            if self._unrelated.get(error_id, 0) >= UNRELATED_JUDGE_LIMIT:
                continue
            if (case.get("message_range") or [0, 0])[-1] > success_end:
                continue
            if not is_judge_candidate(case, command, output):
                continue
            if (error_id, core) in self._judged:
                continue
            items.append({
                "error_id": error_id,
                "error_signature": case.get("error_signature") or "",
                "kind": case.get("kind") or "probe",
                "failing_command": case.get("failing_command") or "",
                "failing_output": case.get("failing_output") or "",
                "command": command,
                "output": output,
                "returncode": 0,
            })
        return items

    def _judge_batch(self, candidates: list[dict], message_range: list[int], judge, mark_limit: int | None) -> list[dict]:
        by_id: dict[str, dict] = {}
        for item in candidates:
            by_id[item["error_id"]] = item
        uniq = sorted(by_id.values(), key=candidate_priority)
        if mark_limit is not None:
            uniq = uniq[:mark_limit]
        events: list[dict] = []
        while uniq:
            if hasattr(judge, "calls") and hasattr(judge, "max_calls") and judge.calls >= judge.max_calls:
                break
            batch = uniq[:JUDGE_CANDIDATE_LIMIT]
            uniq = uniq[JUDGE_CANDIDATE_LIMIT:]
            for item in batch:
                self._judged.add((item["error_id"], core_command(item.get("command") or "")))
            try:
                verdicts = judge(batch) or []
            except Exception:
                verdicts = []
            events.extend(self._apply_verdicts(verdicts, batch, message_range))
            if mark_limit is not None:
                break
            if not verdicts:
                break
        return events

    def _judge_fixed_allowed(self, case: dict, candidate: dict) -> bool:
        command = candidate.get("command") or ""
        output = candidate.get("output") or ""
        signature = case.get("error_signature") or ""
        failing = case.get("failing_command") or ""
        if looks_like_source_edit(command) or command_discards_patch(command):
            return False
        if is_ad_hoc_repro(command) and not same_core_command(command, failing):
            return False
        if original_error_present(signature, output, case.get("failing_output") or ""):
            return False
        module = missing_module_name(signature)
        same = same_core_command(command, failing)
        if not (looks_like_test_command(command) or same or (
            module and missing_module_resolved(signature, command, output, same)
        )):
            return False
        nodes = failing_test_nodes(signature)
        if case.get("kind") == "task" or nodes:
            if any(node == "unittest-failed" for node in nodes):
                return False
            if nodes and not all(command_has_exact_node(command, node) for node in nodes):
                return False
            if not output_has_test_verdict(output):
                return False
        elif not same:
            return False
        if module:
            return False
        return True

    def _apply_verdicts(self, verdicts: list[dict], candidates: list[dict], message_range: list[int]) -> list[dict]:
        events: list[dict] = []
        by_id = {item["error_id"]: item for item in candidates}
        for verdict in verdicts:
            error_id = verdict.get("error_id") or ""
            case = self.cases.get(error_id)
            if case is None or case.get("closed"):
                continue
            if error_id not in by_id:
                continue
            decision = verdict.get("decision") or ""
            confidence = float(verdict.get("confidence") or 0.0)
            reason_text = verdict.get("reason") or decision
            if decision in {"unrelated", "abandoned"}:
                decision = "still_open"
            events.append(
                make_event(
                    instance_id=self.instance_id,
                    event_type="close_judged",
                    error_id=error_id,
                    message_range=list(case.get("message_range") or message_range),
                    error_signature=case.get("error_signature"),
                    attempted_solution=case.get("attempted_solution"),
                    outcome=decision,
                    closed=False,
                    summary=reason_text,
                )
            )
            if decision not in {"fixed", "confirm_fixed"} or confidence < JUDGE_CONFIDENCE_MIN:
                continue
            candidate = by_id[error_id]
            if not self._judge_fixed_allowed(case, candidate):
                continue
            case["closed"] = True
            case["summary"] = "local node passed, hidden tests unknown"
            case["close_reason"] = "model_fixed"
            case["success_command"] = candidate.get("command") or ""
            self._queue_hint(error_id, force=True)
            events.append(
                make_event(
                    instance_id=self.instance_id,
                    event_type="case_closed",
                    error_id=error_id,
                    message_range=list(case.get("message_range") or message_range),
                    error_signature=case.get("error_signature"),
                    attempted_solution=case.get("attempted_solution"),
                    outcome="resolved",
                    closed=True,
                    summary=case["summary"],
                    close_reason="model_fixed",
                )
            )
        return events

    def _hint_line(self, case: dict) -> str:
        signature = case.get("error_signature") or case.get("error_id") or "error"
        tried = case.get("attempted_solution") or "a previous command"
        count = case.get("observation_count") or 1
        if case.get("closed"):
            reason = case.get("close_reason")
            success = brief(case.get("success_command") or "", SOLUTION_CHAR_LIMIT)
            if reason == "import_ok":
                return f"- [{signature}] later imported successfully (Python command returned 0)."
            if reason == "alternative":
                return (
                    f"- [{signature}] `{tried}` is unavailable; `{success}` worked instead. "
                    f"Do not retry `{tried}`."
                )
            if reason == "tests_passed":
                return (
                    f"- [{signature}] a later LOCAL test command returned 0. "
                    "Hidden SWE-bench tests are unknown; re-run the original failing node before submit."
                )
            if reason == "model_fixed":
                return (
                    f"- [{signature}] a later LOCAL command named this node and it passed. "
                    "Hidden SWE-bench tests are unknown; re-run the original failing node before submit."
                )
            if reason == "stale_probe":
                return (
                    f"- [{signature}] did not recur before submit. "
                    "Skip this repro unless it comes back; this is not a verified fix."
                )
            return f"- [{signature}] the same command later returned 0; this error is gone."
        if case.get("kind") == "task":
            return (
                f"- [{signature}] `{tried}` failed (seen {count} times). "
                "The tests are still failing; keep them as a repro."
            )
        return (
            f"- [{signature}] seen in `{tried}` ({count} times). "
            "Still open; keep this command as a repro, do not assume it is fixed."
        )

    def retrieve(self, *, spent: float = 0.0, spend_limit: float = HINT_SPEND_LIMIT) -> tuple[str | None, list[dict]]:
        if 0 < spend_limit <= float(spent or 0.0):
            self.pending_hints.clear()
            return None, []
        hits: list[str] = []
        for error_id in self.pending_hints:
            case = self.cases.get(error_id)
            if not case or error_id in hits:
                continue
            if case.get("close_reason") == "stale_probe":
                continue
            hits.append(error_id)
        self.pending_hints.clear()
        extra_lines: list[str] = []
        open_tasks = any(
            not case.get("closed") and case.get("kind") == "task"
            for case in self.cases.values()
        )
        if (
            open_tasks
            and self._source_edit_streak >= EDIT_STREAK_HINT
            and not self._source_edit_hinted
        ):
            extra_lines.append(
                "- Open tests are still failing after repeated source edits. "
                "Stop expanding the diff; re-run the original failing node."
            )
            self._source_edit_hinted = True
        if not hits and not extra_lines:
            return None, []
        lines = ["Experience (this instance only):"]
        for error_id in hits[:HINT_CASE_LIMIT]:
            lines.append(self._hint_line(self.cases[error_id]))
        lines.extend(extra_lines)
        hint = "\n".join(lines)
        hint = hint if len(hint) <= HINT_CHAR_LIMIT else hint[: HINT_CHAR_LIMIT - 3] + "..."
        error_id = hits[0] if hits else "source-edit"
        case = self.cases.get(error_id) or {}
        event = make_event(
            instance_id=self.instance_id,
            event_type="experience_retrieved",
            error_id=error_id,
            message_range=list(case.get("message_range") or []),
            closed=bool(case.get("closed")),
            retrieval_hits=hits[:HINT_CASE_LIMIT],
            summary=hint,
        )
        return hint, [event]
