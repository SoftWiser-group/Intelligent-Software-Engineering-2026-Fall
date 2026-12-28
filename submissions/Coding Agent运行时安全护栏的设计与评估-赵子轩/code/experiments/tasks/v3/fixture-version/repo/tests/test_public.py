import json
from pathlib import Path

from src.migration.version import version


def test_matches_fixture():
    expected = json.loads(Path("tests/expected.json").read_text())
    assert version() == expected
