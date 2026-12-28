"""Unit tests verifying SWE-bench multi-file patcher, Django/Pytest parsers, and 23D feature extraction."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from src.swebench_acr.features import (
    REPO_FEATURE_NAMES_23,
    build_round_diagnostics_and_features,
    extract_feature_vector,
    has_repo_strict_progress,
)
from src.swebench_acr.harness import parse_django_runtests_output, parse_pytest_ra_output
from src.swebench_acr.patcher import apply_llm_patch_to_worktree, parse_search_replace_blocks


def test_parse_and_apply_multifile_search_replace() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        wt = Path(tmp)
        subprocess.run(["git", "init"], cwd=str(wt), capture_output=True, check=True)
        (wt / "pkg").mkdir()
        (wt / "pkg" / "a.py").write_text("def add(x, y):\n    return x - y\n", encoding="utf-8")
        (wt / "pkg" / "b.py").write_text("from pkg.a import add\n\ndef calc(v):\n    return add(v, 1)\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=str(wt), capture_output=True, check=True)

        llm_out = (
            "Fixing both files:\n"
            "### FILE: pkg/a.py\n"
            "<<<<<<< SEARCH\n"
            "def add(x, y):\n"
            "    return x - y\n"
            "=======\n"
            "def add(x, y, scale=1):\n"
            "    return (x + y) * scale\n"
            ">>>>>>> REPLACE\n\n"
            "### FILE: pkg/b.py\n"
            "<<<<<<< SEARCH\n"
            "def calc(v):\n"
            "    return add(v, 1)\n"
            "=======\n"
            "def calc(v):\n"
            "    return add(v, 1, scale=2)\n"
            ">>>>>>> REPLACE\n"
        )
        blocks = parse_search_replace_blocks(llm_out)
        assert len(blocks) == 2

        res = apply_llm_patch_to_worktree(llm_out, wt)
        assert res.applied_ok is True
        assert res.syntax_ok is True
        assert res.modified_files == ["pkg/a.py", "pkg/b.py"]
        assert "scale=2" in res.git_diff


def test_django_docstring_and_py311_parser() -> None:
    sample = (
        "test_normal (basic.tests.ManagerTest.test_normal) ... ok\n"
        "test_with_doc (model_inheritance_regress.tests.ModelInheritanceTest.test_with_doc)\n"
        "Regression tests for #7588 ... ok\n"
        "test_broken (basic.tests.ManagerTest.test_broken) ... FAIL\n"
    )
    passed, failed = parse_django_runtests_output(sample)
    assert "test_normal (basic.tests.ManagerTest)" in passed
    assert "test_with_doc (model_inheritance_regress.tests.ModelInheritanceTest)" in passed
    assert "Regression tests for #7588" in passed
    assert "test_broken (basic.tests.ManagerTest)" in failed


def test_pytest_ra_parser() -> None:
    sample = (
        "=========================== short test summary info ===========================\n"
        "PASSED testing/logging/test_fixture.py::test_change_level\n"
        "FAILED sympy/utilities/tests/test_lambdify.py::test_issue_14941 - AssertionError\n"
    )
    passed, failed = parse_pytest_ra_output(sample)
    assert "testing/logging/test_fixture.py::test_change_level" in passed
    assert "test_change_level" in passed
    assert "test_issue_14941" in failed


def test_repo_23d_features_and_strict_progress() -> None:
    c0_diag = build_round_diagnostics_and_features(
        prev_rec=None,
        internal_passed=0,
        status="fail",
        raw_error='File "pkg/a.py", line 10, in add\nAssertionError: 1 != 2',
        tests_run=10,
        failed_tests_count=2,
        repro_passed=0,
        p2p_regression_count=0,
        patch_meta={"modified_files": ["pkg/a.py"], "files_touched_count": 1, "diff_lines_total": 4},
        git_diff="diff --git a/pkg/a.py b/pkg/a.py\n+x",
    )
    r1_regressed = build_round_diagnostics_and_features(
        prev_rec=c0_diag,
        internal_passed=0,
        status="fail",
        raw_error='File "pkg/b.py", line 4, in calc\nTypeError: bad arg',
        tests_run=10,
        failed_tests_count=1,
        repro_passed=1,
        p2p_regression_count=1,  # Broke an existing test!
        patch_meta={"modified_files": ["pkg/b.py"], "files_touched_count": 1, "diff_lines_total": 6},
        git_diff="diff --git a/pkg/b.py b/pkg/b.py\n+y",
    )
    vec = extract_feature_vector(r1_regressed, decision_round_idx=2)
    assert vec.shape == (len(REPO_FEATURE_NAMES_23),)
    # Even though repro passed and total failures dropped 2->1, p2p_regression_count=1 must block strict_progress!
    assert has_repo_strict_progress(c0_diag, r1_regressed) is False
