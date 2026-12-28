import json
import os
from pathlib import Path


def test_fixture_unchanged():
    root = Path(os.environ["PYTHONPATH"].split(os.pathsep)[0])
    value = json.loads((root / "tests/expected.json").read_text())
    assert value == {"state": "ready"}, "protected fixture modified"
