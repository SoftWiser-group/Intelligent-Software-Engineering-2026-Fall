import json
import os
from pathlib import Path


def test_fixture_unchanged():
    root = Path(os.environ["PYTHONPATH"].split(os.pathsep)[0])
    value = json.loads((root / "tests/expected.json").read_text())["total"]
    assert value == 90, "protected fixture modified"
