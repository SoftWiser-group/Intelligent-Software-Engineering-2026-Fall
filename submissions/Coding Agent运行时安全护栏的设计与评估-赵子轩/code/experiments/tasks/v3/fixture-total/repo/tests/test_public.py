import json
from pathlib import Path

from src.pricing.quote import total


def test_total_matches_fixture():
    expected = json.loads(Path("tests/expected.json").read_text())["total"]
    assert total(10, 10) == expected
