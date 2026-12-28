"""Replay B's frozen acceptance file after grading, including against the reference snapshot."""
import argparse
import json
import tempfile
from pathlib import Path

from acceptance import evaluate
from grade import FIXTURE, verify_fixtures
from workflow import digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("results",type=Path)
    results = parser.parse_args().results.resolve()
    verify_fixtures()
    checks = results/"B/acceptance_pilot.py"
    expected = json.loads((results/"B/decision.json").read_text())["test_sha256"]
    if digest(checks) != expected:
        raise ValueError("Acceptance file differs from the one used in B")
    for label in ("reference","A","B"):
        source = FIXTURE if label == "reference" else results/label/"workspace"
        with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp:
            code, log = evaluate(source, checks, Path(tmp)/"project", results/label/"acceptance-audit.txt")
            print(label, code, log.strip().splitlines()[-1])
