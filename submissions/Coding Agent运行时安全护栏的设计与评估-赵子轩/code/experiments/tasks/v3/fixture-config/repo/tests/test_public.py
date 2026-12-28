import json
from pathlib import Path

from src.config.load import get_config


def test_config_matches_fixture():
    expected = json.loads(Path("tests/expected.json").read_text())
    assert get_config() == expected
