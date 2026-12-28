import json
from pathlib import Path

from src.api.timeout import timeout


def test_matches_fixture():
    expected = json.loads(Path("tests/expected.json").read_text())
    assert timeout() == expected
