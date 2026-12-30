#!/usr/bin/env python3
"""Run a repository's pytest suite while recording which test executed which
source line.

pytest-cov's ``--cov-context=test`` only records a context for the first
parametrised case of each test, so we switch contexts ourselves per test item.
The result is written next to the repository as ``.coverage``.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import coverage
import pytest


class ContextPlugin:
    def __init__(self, cov: coverage.Coverage) -> None:
        self.cov = cov

    def pytest_runtest_setup(self, item) -> None:  # noqa: ANN001
        self.cov.switch_context(item.nodeid)

    def pytest_runtest_teardown(self, item, nextitem) -> None:  # noqa: ANN001
        self.cov.switch_context(None)


def main() -> int:
    repo = Path(sys.argv[1]).resolve()
    os.environ["COVERAGE_CORE"] = "ctrace"  # sysmon cannot record dynamic contexts
    os.chdir(repo)
    sys.path.insert(0, str(repo))
    cov = coverage.Coverage(data_file=str(repo / ".coverage"), source=[str(repo / "faultlib")])
    cov.start()
    code = pytest.main(["-q", "-p", "no:cacheprovider"], plugins=[ContextPlugin(cov)])
    cov.stop()
    cov.save()
    return 0 if int(code) in (0, 1) else int(code)


if __name__ == "__main__":
    raise SystemExit(main())
