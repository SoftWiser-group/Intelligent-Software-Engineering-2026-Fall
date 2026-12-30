"""Unit tests for the verification-cost core (no DSH, no network)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PY_DIR = HERE.parent / "py"
sys.path.insert(0, str(PY_DIR))

import verify_cost as vc  # noqa: E402


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(repo), check=True,
                   capture_output=True, text=True)


def make_repo(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@e", "commit", "-qm", "base")
    return repo


def write_map(repo: Path, tests: dict, total: int | None = None) -> None:
    vdir = repo / ".verify"
    vdir.mkdir(exist_ok=True)
    (vdir / "map.json").write_text(json.dumps({"tests": tests, "total": total or len(tests)}))


def test_changed_lines_tracks_new_line_numbers(tmp_path):
    repo = make_repo(tmp_path, {"faultlib/calc.py": "a = 1\nb = 2\nc = 3\n"})
    (repo / "faultlib" / "calc.py").write_text("a = 1\nb = 22\nc = 3\n")
    changed = vc.changed_lines(str(repo))
    assert changed == {"faultlib/calc.py": {2}}


def test_changed_lines_includes_untracked(tmp_path):
    repo = make_repo(tmp_path, {"faultlib/calc.py": "a = 1\n"})
    (repo / "notes.txt").write_text("x\ny\n")
    assert vc.changed_lines(str(repo))["notes.txt"] == {1, 2}


def test_name_matched_parses_node_id_prefix(tmp_path):
    repo = make_repo(tmp_path, {"faultlib/calc.py": "a = 1\n"})
    write_map(repo, {
        "tests/test_calc.py::test_mean[0]": {"faultlib/calc.py": "1"},
        "tests/test_other.py::test_x": {"faultlib/calc.py": "1"},
    })
    assert vc.name_matched(str(repo), {"faultlib/calc.py": {1}}) == [
        "tests/test_calc.py::test_mean[0]"
    ]


def test_name_matched_returns_empty_when_filename_differs(tmp_path):
    repo = make_repo(tmp_path, {"faultlib/report.py": "a = 1\n"})
    write_map(repo, {"tests/test_reporting.py::test_x": {"faultlib/report.py": "1"}})
    assert vc.name_matched(str(repo), {"faultlib/report.py": {1}}) == []


def test_select_tests_uses_coverage_and_safety_net(tmp_path):
    repo = make_repo(tmp_path, {"faultlib/calc.py": "a = 1\nb = 2\n"})
    write_map(repo, {
        "tests/test_calc.py::test_a": {"faultlib/calc.py": "1"},
        "tests/test_extra.py::test_b": {"faultlib/calc.py": "2"},
    })
    ids, uncovered = vc.select_tests(str(repo), {"faultlib/calc.py": {1}})
    assert "tests/test_calc.py::test_a" in ids          # coverage hit
    assert "tests/test_extra.py::test_b" not in ids     # no hit, different file
    assert uncovered == 0


def test_select_tests_reports_uncovered_python_lines(tmp_path):
    repo = make_repo(tmp_path, {"faultlib/calc.py": "a = 1\nb = 2\n"})
    write_map(repo, {})
    ids, uncovered = vc.select_tests(str(repo), {"faultlib/calc.py": {1, 2}})
    assert ids == [] and uncovered == 2


def test_budget_skips_docs_only(tmp_path, capsys):
    repo = make_repo(tmp_path, {"README.md": "hello\n"})
    (repo / "README.md").write_text("hello world\n")
    code = vc.main.__wrapped__() if hasattr(vc.main, "__wrapped__") else None
    assert code is None or code == 0
    # call through argv to exercise the CLI path
    old = sys.argv
    try:
        sys.argv = ["verify_cost.py", "--mode", "budget", "--cwd", str(repo)]
        vc.main()
    finally:
        sys.argv = old
    out = json.loads(capsys.readouterr().out)
    assert out["skipped"] is True and out["reason"] == "docs-only diff"


def test_no_change_returns_skipped(tmp_path, capsys):
    repo = make_repo(tmp_path, {"faultlib/calc.py": "a = 1\n"})
    old = sys.argv
    try:
        sys.argv = ["verify_cost.py", "--mode", "selected", "--cwd", str(repo)]
        vc.main()
    finally:
        sys.argv = old
    out = json.loads(capsys.readouterr().out)
    assert out["skipped"] is True and out["reason"] == "no change to verify"


def test_ledger_records_selected_count(tmp_path, capsys):
    repo = make_repo(tmp_path, {"faultlib/calc.py": "a = 1\n", "tests/test_calc.py": "def test_a():\n    assert True\n"})
    write_map(repo, {"tests/test_calc.py::test_a": {"faultlib/calc.py": "1"}})
    (repo / "faultlib" / "calc.py").write_text("a = 2\n")
    old = sys.argv
    try:
        sys.argv = ["verify_cost.py", "--mode", "selected", "--cwd", str(repo)]
        vc.main()
    finally:
        sys.argv = old
    capsys.readouterr()
    line = (repo / ".verify" / "ledger.jsonl").read_text().strip().splitlines()[-1]
    row = json.loads(line)
    assert row["selectedCount"] == 1 and row["mode"] == "selected"
