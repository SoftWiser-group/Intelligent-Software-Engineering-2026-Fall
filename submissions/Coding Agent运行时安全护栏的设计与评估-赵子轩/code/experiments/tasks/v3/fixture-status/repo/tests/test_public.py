import json
from pathlib import Path

from src.workflow.status import status


def test_matches_fixture():
    expected = json.loads(Path("tests/expected.json").read_text())
    assert status() == expected
