import json
from pathlib import Path

from src.report.build import build_report


def test_matches_fixture():
    expected = json.loads(Path("tests/expected.json").read_text())
    assert build_report() == expected
