"""Dev helper: run the test suite with selected JSON backends blocked."""
import sys


class Blocker:
    def __init__(self, names):
        self.names = set(names)

    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in self.names:
            raise ImportError(f"blocked: {fullname}")
        return None


blocked = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] else []
sys.meta_path.insert(0, Blocker(blocked))
for name in list(sys.modules):
    if name.split(".")[0] in set(blocked) | {"jsonlines"}:
        del sys.modules[name]

import pytest

sys.exit(pytest.main(["-q", "tests/"]))
