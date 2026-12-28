"""CI output parsing (unittest & pytest) and exact 17-dim zero-token feature extraction.

Numerical parity guarantee:
  `parse_error_signature`, `clean_traceback_text`, `compute_ci_diagnostics`,
  `compute_progress_features`, and `extract_17d_features` match `src/06_repair_ci.py`,
  `src/11_multiround_repair.py`, and `src/12_analyze_multiround_routing.py` bit-for-bit.
"""

from __future__ import annotations

import math
import re
from typing import Any

import numpy as np

ERROR_CATEGORIES: tuple[str, ...] = (
    "AssertionError",
    "ValueError",
    "TypeError",
    "AttributeError",
    "KeyError",
    "ImportError",
    "Timeout",
    "OtherRuntime",
)

FEATURE_NAMES_17: list[str] = [
    "error_is_assertion",
    "error_is_timeout_or_import",
    "is_import_err",
    "is_type_err",
    "failed_tests_count",
    "tests_run",
    "fail_ratio",
    "raw_error_len",
    "traceback_depth",
    "has_task_func_frame",
    "round_idx",
    "delta_failed_tests",
    "stagnation_rounds",
    "code_changed",
    "progress_better",
    "progress_worse",
    "trans_assert_to_assert",
]

_CANONICAL_EXCEPTIONS: dict[str, str] = {
    "AssertionError": "AssertionError",
    "ValueError": "ValueError",
    "TypeError": "TypeError",
    "AttributeError": "AttributeError",
    "KeyError": "KeyError",
    "ImportError": "ImportError",
    "ModuleNotFoundError": "ImportError",
}

_EXC_LINE_RE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Warning|NotFound|Exit|Failure))\s*:",
    re.MULTILINE,
)
_PYTEST_EXC_LINE_RE = re.compile(
    r"^E\s+([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Warning|NotFound|Exit|Failure))\s*:",
    re.MULTILINE,
)
_TEST_HEADER_RE = re.compile(r"(?:__test__|test__)\.TestCases\.([A-Za-z0-9_]+)\s*:")
_TEST_FRAME_RE = re.compile(
    r'File\s+"__test__\.py",\s+line\s+\d+,\s+in\s+(test_[A-Za-z0-9_]+|run_test_[A-Za-z0-9_]+)'
)
_PYTEST_FAILED_TEST_RE = re.compile(
    r"(?:^FAILED\s+[^\s:]+::(?:[^\s:]+::)?(test_[A-Za-z0-9_\[\]-]+)|^_{3,}\s+(?:[A-Za-z0-9_]+\.)?(test_[A-Za-z0-9_\[\]-]+)\s+_{3,})",
    re.MULTILINE,
)
_SITE_PKG_PATH_RE = re.compile(
    r'[A-Za-z]:\\[^"\r\n]*?\\site-packages\\|/[^"\r\n]*?/site-packages/',
    re.IGNORECASE,
)
_VENV_LIB_PATH_RE = re.compile(
    r'[A-Za-z]:\\[^"\r\n]*?\\\.venv\\Lib\\|/[^"\r\n]*?/\.venv/lib/python[0-9.]+/',
    re.IGNORECASE,
)

# Summary line regexes for raw unittest and pytest outputs
_UNITTEST_RAN_RE = re.compile(r"Ran\s+(\d+)\s+test(?:s)?\s+in\s+[0-9.]+s")
_UNITTEST_FAIL_RE = re.compile(r"failures=(\d+)")
_UNITTEST_ERR_RE = re.compile(r"errors=(\d+)")
_PYTEST_SUMMARY_TOKEN_RE = re.compile(r"(\d+)\s+(passed|failed|error|errors|skipped|xfailed|xpassed)")


def clean_traceback_text(raw_error: str, max_chars: int = 1000) -> str:
    """Deterministically normalize and trim a CI traceback to <= max_chars.

    Matches `src/06_repair_ci.py::_clean_traceback_text` identically.
    """
    if not raw_error:
        return ""

    text = raw_error.replace("\r\n", "\n").replace("\r", "\n")
    text = _SITE_PKG_PATH_RE.sub("<site-packages>/", text)
    text = _VENV_LIB_PATH_RE.sub("<stdlib>/", text)

    cleaned_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and set(stripped) <= {"^", "~", " "}:
            continue
        cleaned_lines.append(line.rstrip())

    compact_lines: list[str] = []
    prev_blank = False
    for line in cleaned_lines:
        is_blank = not line.strip()
        if is_blank and prev_blank:
            continue
        compact_lines.append(line)
        prev_blank = is_blank

    cleaned = "\n".join(compact_lines).strip()
    if len(cleaned) <= max_chars:
        return cleaned

    prefix = "...[truncated]\n"
    budget = max(100, max_chars - len(prefix))
    tail = cleaned[-budget:]
    nl_pos = tail.find("\n")
    if 0 < nl_pos < budget // 3:
        tail = tail[nl_pos + 1 :]
    return prefix + tail.lstrip("\n")


def parse_error_signature(
    r0_status: str,
    r0_error: str,
    max_trace_chars: int = 1000,
) -> dict[str, Any]:
    """Deterministically extract structured error metadata and concise traceback.

    Matches `src/06_repair_ci.py::parse_error_signature` identically on unittest traces,
    while also supporting pytest `E   <Exception>:` lines and pytest failed test headers.
    """
    status = (r0_status or "").strip().lower()
    err = r0_error or ""

    # 1. Determine error_category & concrete exception_type
    if status == "timeout" or "Timed out after" in err:
        error_category = "Timeout"
        exception_type = "TimeoutError"
    elif status == "syntax_error":
        error_category = "OtherRuntime"
        exception_type = "SyntaxError"
    else:
        exc_matches = _EXC_LINE_RE.findall(err)
        if not exc_matches:
            exc_matches = _PYTEST_EXC_LINE_RE.findall(err)
        if exc_matches:
            raw_exc = exc_matches[-1].split(".")[-1]
            exception_type = raw_exc
            error_category = _CANONICAL_EXCEPTIONS.get(raw_exc, "OtherRuntime")
        elif (
            "AssertionError" in err
            or "Lists differ:" in err
            or "First differing element" in err
            or " != " in err
            or "\nE       assert " in err
            or err.startswith("E       assert ")
        ):
            exception_type = "AssertionError"
            error_category = "AssertionError"
        else:
            exception_type = "UnknownError"
            error_category = "OtherRuntime"

    # 2. Extract failing test method name (unittest first for exact parity, then pytest fallback)
    failed_test_name = "unknown"
    m_hdr = _TEST_HEADER_RE.search(err)
    if m_hdr:
        failed_test_name = m_hdr.group(1)
    else:
        frame_matches = _TEST_FRAME_RE.findall(err)
        if frame_matches:
            failed_test_name = frame_matches[-1]
        else:
            m_pytest = _PYTEST_FAILED_TEST_RE.search(err)
            if m_pytest:
                failed_test_name = m_pytest.group(1) or m_pytest.group(2) or "unknown"

    # 3. Clean & bound traceback tail
    cleaned_trace = clean_traceback_text(err, max_chars=max_trace_chars)

    # 4. Deterministic traceback complexity signals (zero token cost)
    non_empty_lines = [ln for ln in err.splitlines() if ln.strip()]
    traceback_depth = len(re.findall(r'File\s+"[^"]+",\s+line\s+\d+', err))
    if traceback_depth == 0:
        # Support pytest short traceback frames like `test_file.py:42: AssertionError`
        pytest_frames = re.findall(r"^[^\s:]+\.py:\d+:", err, re.MULTILINE)
        if pytest_frames:
            traceback_depth = len(pytest_frames)
    has_task_func_frame = int("in task_func" in err)

    return {
        "error_category": error_category,
        "exception_type": exception_type,
        "failed_test_name": failed_test_name,
        "cleaned_traceback": cleaned_trace,
        "raw_error_len": len(err),
        "cleaned_trace_len": len(cleaned_trace),
        "traceback_lines": len(non_empty_lines),
        "traceback_depth": traceback_depth,
        "has_task_func_frame": has_task_func_frame,
        "error_is_assertion": int(error_category == "AssertionError"),
        "error_is_runtime": int(error_category != "AssertionError"),
        "error_is_timeout_or_import": int(error_category in {"Timeout", "ImportError"}),
    }


def _coarse_error_class(passed: int, error_is_assertion: int) -> str:
    if passed == 1:
        return "Pass"
    return "Assert" if error_is_assertion == 1 else "RT"


def compute_ci_diagnostics(
    passed: int,
    status: str,
    raw_error: str,
    tests_run: int,
    num_failures: int,
    num_errors: int,
    max_trace_chars: int = 1000,
) -> dict[str, Any]:
    """Compute standardized per-round CI diagnostic features.

    Matches `src/11_multiround_repair.py::compute_ci_diagnostics` identically.
    """
    passed_i = int(passed)
    tr = max(0, int(tests_run))
    nf = max(0, int(num_failures))
    ne = max(0, int(num_errors))

    if passed_i == 1:
        return {
            "error_category": "Passed",
            "exception_type": "None",
            "failed_test_name": "",
            "cleaned_traceback": "",
            "raw_error_len": 0,
            "cleaned_trace_len": 0,
            "traceback_lines": 0,
            "traceback_depth": 0,
            "has_task_func_frame": 0,
            "error_is_assertion": 0,
            "error_is_runtime": 0,
            "error_is_timeout_or_import": 0,
            "tests_run": tr,
            "num_failures": 0,
            "num_errors": 0,
            "failed_tests_count": 0,
            "fail_ratio": 0.0,
        }

    sig = parse_error_signature(
        r0_status=status,
        r0_error=raw_error,
        max_trace_chars=max_trace_chars,
    )
    failed_cnt = nf + ne
    if failed_cnt <= 0:
        failed_cnt = 1
    if tr > 0:
        fail_ratio = round(min(1.0, failed_cnt / float(tr)), 4)
    else:
        fail_ratio = 1.0

    return {
        "error_category": sig["error_category"],
        "exception_type": sig["exception_type"],
        "failed_test_name": sig["failed_test_name"],
        "cleaned_traceback": sig["cleaned_traceback"],
        "raw_error_len": int(sig["raw_error_len"]),
        "cleaned_trace_len": int(sig["cleaned_trace_len"]),
        "traceback_lines": int(sig["traceback_lines"]),
        "traceback_depth": int(sig["traceback_depth"]),
        "has_task_func_frame": int(sig["has_task_func_frame"]),
        "error_is_assertion": int(sig["error_is_assertion"]),
        "error_is_runtime": int(sig["error_is_runtime"]),
        "error_is_timeout_or_import": int(sig["error_is_timeout_or_import"]),
        "tests_run": tr,
        "num_failures": nf,
        "num_errors": ne,
        "failed_tests_count": int(failed_cnt),
        "fail_ratio": float(fail_ratio),
    }


def compute_progress_features(
    prev_rec: dict[str, Any] | None,
    curr_diag: dict[str, Any],
    curr_passed: int,
    curr_code: str = "",
    source_code: str | None = None,
) -> dict[str, Any]:
    """Compute cross-round dynamic progress features comparing round r vs round r-1.

    Matches `src/11_multiround_repair.py::compute_progress_features` identically.
    """
    curr_coarse = _coarse_error_class(int(curr_passed), int(curr_diag["error_is_assertion"]))
    if prev_rec is None:
        return {
            "prev_failed_tests_count": int(curr_diag["failed_tests_count"]),
            "delta_failed_tests": 0,
            "progress_state": "same",
            "stagnation_rounds": 0,
            "error_transition": f"Init->{curr_coarse}",
            "code_changed": 0,
        }

    prev_failed = int(prev_rec["failed_tests_count"])
    curr_failed = int(curr_diag["failed_tests_count"])
    prev_tr = int(prev_rec.get("tests_run", 0))
    curr_tr = int(curr_diag["tests_run"])
    prev_stag = int(prev_rec.get("stagnation_rounds", 0))
    prev_coarse = _coarse_error_class(
        int(prev_rec.get("passed", 0)),
        int(prev_rec.get("error_is_assertion", 0)),
    )

    delta_failed = prev_failed - curr_failed  # Positive => Better

    if int(curr_passed) == 1:
        progress_state = "better"
    elif prev_tr > 0 and curr_tr == 0:
        progress_state = "worse"
    elif prev_tr == 0 and curr_tr > 0:
        progress_state = "better"
    elif delta_failed > 0:
        progress_state = "better"
    elif delta_failed < 0:
        progress_state = "worse"
    else:
        progress_state = "same"

    stagnation_rounds = 0 if (int(curr_passed) == 1 or progress_state == "better") else (prev_stag + 1)

    ref_code = source_code if source_code is not None else str(prev_rec.get("extracted_code", prev_rec.get("code", "")))
    code_changed = int(curr_code.strip() != ref_code.strip())

    return {
        "prev_failed_tests_count": prev_failed,
        "delta_failed_tests": int(delta_failed),
        "progress_state": progress_state,
        "stagnation_rounds": int(stagnation_rounds),
        "error_transition": f"{prev_coarse}->{curr_coarse}",
        "code_changed": code_changed,
    }


def extract_feature_map(state_rec: dict[str, Any], round_idx: int) -> dict[str, float]:
    """Build the full normalized zero-token feature dictionary for a pre-decision state."""
    prog = str(state_rec.get("progress_state", "same"))
    trans = str(state_rec.get("error_transition", "Init->RT"))
    cat = str(state_rec.get("error_category", "OtherRuntime"))

    feat_map: dict[str, float] = {
        "round_idx": float(round_idx),
        "error_is_assertion": float(state_rec.get("error_is_assertion", 0)),
        "error_is_runtime": float(state_rec.get("error_is_runtime", 0)),
        "error_is_timeout_or_import": float(state_rec.get("error_is_timeout_or_import", 0)),
        "is_import_err": float(cat == "ImportError"),
        "is_type_err": float(cat == "TypeError"),
        "failed_tests_count": float(math.log1p(max(0.0, float(state_rec.get("failed_tests_count", 1))))),
        "tests_run": float(math.log1p(max(0.0, float(state_rec.get("tests_run", 0))))),
        "fail_ratio": float(state_rec.get("fail_ratio", 1.0)),
        "raw_error_len": float(math.log1p(max(0.0, float(state_rec.get("raw_error_len", 0))))),
        "traceback_depth": float(math.log1p(max(0.0, float(state_rec.get("traceback_depth", 0))))),
        "has_task_func_frame": float(state_rec.get("has_task_func_frame", 0)),
        "prev_failed_tests_count": float(
            math.log1p(max(0.0, float(state_rec.get("prev_failed_tests_count", 1))))
        ),
        "delta_failed_tests": float(state_rec.get("delta_failed_tests", 0)),
        "stagnation_rounds": float(state_rec.get("stagnation_rounds", 0)),
        "code_changed": float(state_rec.get("code_changed", 0)),
        "progress_better": float(prog == "better"),
        "progress_same": float(prog == "same"),
        "progress_worse": float(prog == "worse"),
        "trans_rt_to_assert": float(trans == "RT->Assert"),
        "trans_assert_to_assert": float(trans == "Assert->Assert"),
        "trans_rt_to_rt": float(trans == "RT->RT"),
        "trans_assert_to_rt": float(trans == "Assert->RT"),
    }
    for c in ERROR_CATEGORIES:
        feat_map[f"cat_{c}"] = float(cat == c)
    return feat_map


def extract_17d_features(
    state_rec: dict[str, Any],
    round_idx: int,
    feature_names: list[str] | None = None,
) -> np.ndarray:
    """Build the exact 17-dimensional zero-token feature vector for L2-LR inference.

    Matches `src/11_multiround_repair.py::_extract_feature_vector` and
    `src/12_analyze_multiround_routing.py::build_step_feature_matrix` identically.
    """
    names = feature_names if feature_names is not None else FEATURE_NAMES_17
    feat_map = extract_feature_map(state_rec, round_idx)
    return np.array([feat_map.get(name, 0.0) for name in names], dtype=float)


def parse_unittest_output(output: str) -> dict[str, Any]:
    """Parse raw `unittest` CLI output into structured test counts and diagnostics."""
    text = output or ""
    tests_run = 0
    num_failures = 0
    num_errors = 0

    m_ran = _UNITTEST_RAN_RE.search(text)
    if m_ran:
        tests_run = int(m_ran.group(1))

    m_fail = _UNITTEST_FAIL_RE.search(text)
    if m_fail:
        num_failures = int(m_fail.group(1))
    m_err = _UNITTEST_ERR_RE.search(text)
    if m_err:
        num_errors = int(m_err.group(1))

    if tests_run > 0 and num_failures == 0 and num_errors == 0 and re.search(r"(?m)^OK\b", text):
        passed = 1
        status = "pass"
    elif "SyntaxError:" in text and tests_run == 0:
        passed = 0
        status = "syntax_error"
        num_errors = max(1, num_errors)
    elif "Timed out after" in text:
        passed = 0
        status = "timeout"
        num_errors = max(1, num_errors)
    else:
        passed = 0
        status = "fail"
        if num_failures == 0 and num_errors == 0:
            # Count FAIL: / ERROR: headers if summary line was truncated
            num_failures = len(re.findall(r"(?m)^FAIL:\s+", text))
            num_errors = len(re.findall(r"(?m)^ERROR:\s+", text))

    diag = compute_ci_diagnostics(
        passed=passed,
        status=status,
        raw_error="" if passed == 1 else text,
        tests_run=tests_run,
        num_failures=num_failures,
        num_errors=num_errors,
    )
    return {
        "framework": "unittest",
        "passed": passed,
        "status": status,
        "tests_run": tests_run,
        "num_failures": num_failures,
        "num_errors": num_errors,
        "raw_error": "" if passed == 1 else text[-1500:],
        "diagnostics": diag,
    }


def parse_pytest_output(output: str) -> dict[str, Any]:
    """Parse raw `pytest` CLI output into structured test counts and diagnostics."""
    text = output or ""
    counts: dict[str, int] = {
        "passed": 0,
        "failed": 0,
        "error": 0,
        "errors": 0,
        "skipped": 0,
        "xfailed": 0,
        "xpassed": 0,
    }

    # Prefer the final summary line (e.g., "=== 2 failed, 3 passed in 0.14s ===")
    summary_lines = [
        ln for ln in text.splitlines()
        if re.search(r"\b(?:passed|failed|error|errors)\b", ln) and (" in " in ln or "===" in ln)
    ]
    target_line = summary_lines[-1] if summary_lines else text
    for num_str, kind in _PYTEST_SUMMARY_TOKEN_RE.findall(target_line):
        counts[kind] = counts.get(kind, 0) + int(num_str)

    n_passed = counts["passed"] + counts["xpassed"]
    n_failed = counts["failed"]
    n_errors = counts["error"] + counts["errors"]
    tests_run = n_passed + n_failed + n_errors

    if tests_run > 0 and n_failed == 0 and n_errors == 0:
        passed = 1
        status = "pass"
    elif "SyntaxError:" in text and tests_run == 0:
        passed = 0
        status = "syntax_error"
        n_errors = max(1, n_errors)
    elif "Timed out after" in text:
        passed = 0
        status = "timeout"
        n_errors = max(1, n_errors)
    else:
        passed = 0
        status = "fail"
        if n_failed == 0 and n_errors == 0:
            n_failed = len(re.findall(r"(?m)^FAILED\s+", text))
            n_errors = len(re.findall(r"(?m)^ERROR\s+", text))
            tests_run = max(tests_run, n_failed + n_errors)

    diag = compute_ci_diagnostics(
        passed=passed,
        status=status,
        raw_error="" if passed == 1 else text,
        tests_run=tests_run,
        num_failures=n_failed,
        num_errors=n_errors,
    )
    return {
        "framework": "pytest",
        "passed": passed,
        "status": status,
        "tests_run": tests_run,
        "num_failures": n_failed,
        "num_errors": n_errors,
        "raw_error": "" if passed == 1 else text[-1500:],
        "diagnostics": diag,
    }


def parse_ci_output(output: str, framework: str = "auto") -> dict[str, Any]:
    """Auto-detect unittest vs pytest output and parse into standardized CI diagnostics."""
    fw = (framework or "auto").strip().lower()
    if fw == "unittest":
        return parse_unittest_output(output)
    if fw == "pytest":
        return parse_pytest_output(output)

    text = output or ""
    if _UNITTEST_RAN_RE.search(text) or "__test__.TestCases." in text:
        return parse_unittest_output(text)
    if (
        "short test summary info" in text
        or re.search(r"(?m)^(?:FAILED|ERROR)\s+\S+::", text)
        or re.search(r"={3,}\s+\d+\s+(?:failed|passed|error)", text)
        or "\nE       " in text
    ):
        return parse_pytest_output(text)
    return parse_unittest_output(text)
