"""Isolated temporary sandbox with per-test pass/fail tracking for multi-hunk carryover."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

import tempfile
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from .worker import run_worker


TB_LINE_RE = re.compile(r'File "([^"]+)", line (\d+), in ([A-Za-z0-9_<>]+)')

_UNITTEST_JSON_RUNNER = r"""
import json, os, sys, traceback, unittest

repo_dir = os.path.abspath(sys.argv[1])
pattern = sys.argv[2]
sys.path.insert(0, repo_dir)

loader = unittest.TestLoader()
suite = loader.discover(repo_dir, pattern=pattern)

def iter_tests(s):
    for item in s:
        if isinstance(item, unittest.TestSuite):
            yield from iter_tests(item)
        else:
            yield item

passed_ids, failed_ids, error_types, tb_blobs = [], [], [], []
for tc in iter_tests(suite):
    res = unittest.TestResult()
    tc.run(res)
    if res.wasSuccessful() and not res.skipped:
        passed_ids.append(tc.id())
    else:
        failed_ids.append(tc.id())
        for _, tb in res.failures + res.errors:
            tb_blobs.append(tb)

print(json.dumps({
    "passed_ids": passed_ids,
    "failed_ids": failed_ids,
    "tb_text": "\n".join(tb_blobs),
}))
"""


@dataclass
class TestRunResult:
    passed: bool
    total_tests: int
    passed_ids: Set[str] = field(default_factory=set)
    failed_ids: Set[str] = field(default_factory=set)
    tb_text: str = ""
    traceback_locs: List[Tuple[str, int, str]] = field(default_factory=list)
    error_types: List[str] = field(default_factory=list)


class RepoSandbox:
    """Manages isolated repo state with checkpointing for progressive multi-hunk repair."""

    def __init__(self, files: Dict[str, str]) -> None:
        self.current_files = dict(files)
        self.temp_dir = tempfile.mkdtemp(prefix="patchgraph_")
        try:
            for name, content in self.current_files.items():
                self.apply_patch(name, content)
        except Exception:
            self.cleanup()
            raise

    def apply_patch(self, rel_path: str, new_source: str) -> None:
        root = os.path.realpath(self.temp_dir)
        full = os.path.realpath(os.path.join(root, rel_path))
        if os.path.isabs(rel_path) or os.path.commonpath([root, full]) != root:
            raise ValueError("File must be inside the temporary repository")
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(new_source)

    def commit_checkpoint(self, rel_path: str, new_source: str) -> None:
        """Persist a verified partial fix so subsequent iterations repair remaining faults."""
        self.current_files[rel_path] = new_source
        self.apply_patch(rel_path, new_source)

    def restore_file(self, rel_path: str) -> None:
        self.apply_patch(rel_path, self.current_files[rel_path])

    def run_tests(self, pattern: str = "test_*.py", timeout: float = 2.0) -> TestRunResult:
        try:
            proc = run_worker(self.temp_dir, _UNITTEST_JSON_RUNNER, [self.temp_dir, pattern], timeout)
        except subprocess.TimeoutExpired:
            return TestRunResult(passed=False, total_tests=0, error_types=["TimeoutError"])

        if proc.returncode != 0 or not proc.stdout.strip():
            return TestRunResult(
                passed=False,
                total_tests=0,
                tb_text=proc.stderr,
                error_types=re.findall(r"\b([A-Z][A-Za-z]+Error)\b", proc.stderr),
            )

        try:
            payload = json.loads(proc.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            return TestRunResult(passed=False, total_tests=0, tb_text=proc.stderr)

        p_ids = set(payload["passed_ids"])
        f_ids = set(payload["failed_ids"])
        tb_text = payload["tb_text"]
        total = len(p_ids) + len(f_ids)

        tb_locs: List[Tuple[str, int, str]] = []
        abs_root = os.path.abspath(self.temp_dir)
        for fpath, ln_s, func in TB_LINE_RE.findall(tb_text):
            abs_f = os.path.abspath(fpath)
            if abs_f.startswith(abs_root + os.sep):
                rel = os.path.relpath(abs_f, abs_root)
                if not os.path.basename(rel).startswith(("test_", "holdout_")):
                    tb_locs.append((rel, int(ln_s), func))

        err_types = list(dict.fromkeys(re.findall(r"\b([A-Z][A-Za-z]+Error|AssertionError)\b", tb_text)))
        return TestRunResult(
            passed=(total > 0 and len(f_ids) == 0),
            total_tests=total,
            passed_ids=p_ids,
            failed_ids=f_ids,
            tb_text=tb_text,
            traceback_locs=tb_locs,
            error_types=err_types,
        )

    def cleanup(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)
