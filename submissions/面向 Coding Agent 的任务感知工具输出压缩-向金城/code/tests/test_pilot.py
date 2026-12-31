"""Exercise the real, local test/read/check workflow in a disposable working copy."""

import json
import shutil

import pytest

from agent_pilot import check_change, observation, prepare, verify_patch
from experiment import FIXTURES


@pytest.fixture()
def trial(tmp_path):
    base = tmp_path / "sessions"
    prepare(base)
    return base / "N2"


def test_repair_and_read(trial):
    first = observation(trial, "test")
    assert "reward_points(50)" in first and "shipping_fee(100)" not in first
    before = (trial / "before.txt").read_bytes()
    with pytest.raises(ValueError):
        observation(trial, "test")
    assert "assert 8 == 0" in observation(trial, "read", 3)
    assert (trial / "before.txt").read_bytes() == before
    shutil.copyfile(FIXTURES / "repairs" / "shipping.py", trial / "cart.py")
    assert observation(trial, "check") == "PASS"
    assert verify_patch(trial, "shipping")
    events = json.loads((trial / "session.json").read_text(encoding="utf-8"))
    assert [m["tokens"] for m in events] == [69, 47, 1]


def test_unknown_session_state(trial):
    for action in ("read", "check"):
        with pytest.raises(ValueError):
            observation(trial, action, 1)


def test_reject_unrelated_change(trial):
    shutil.copyfile(FIXTURES / "repairs" / "reward.py", trial / "cart.py")
    with pytest.raises(ValueError, match="outside"):
        check_change(trial, "shipping")


def test_reject_changed_tests(trial):
    (trial / "test_cart.py").write_text("pass\n", encoding="utf-8")
    with pytest.raises(ValueError, match="tests"):
        check_change(trial, "shipping")
    with pytest.raises(ValueError, match="tests"):
        observation(trial, "check")


def test_reject_changed_task(trial):
    (trial / "task.txt").write_text("coupon", encoding="utf-8")
    with pytest.raises(ValueError, match="task description"):
        observation(trial, "test")
