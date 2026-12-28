"""Pytest plug-in to preserve finished cases even when a candidate hangs."""
import collections
import json
import os
from pathlib import Path

counts = collections.Counter()
active = {}
report = Path(os.environ["SSE_CASES"])

def pytest_runtest_logstart(nodeid, location):
    counts[nodeid] += 1
    active[nodeid] = {"id": f"{nodeid}#{counts[nodeid]}", "outcome": "passed"}

def pytest_runtest_logreport(report):
    case = active[report.nodeid]
    if report.failed or report.skipped:
        case["outcome"] = report.outcome
    if report.when == "teardown":
        with Path(os.environ["SSE_CASES"]).open("a") as out:
            out.write(json.dumps(case) + "\n")
