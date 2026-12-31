"""CLI output contract, safe fallback and archive integrity tests."""

import json
import os
import shutil
import subprocess
import sys

import pytest

import evidence
from compressor import FailureLog, tokens
from experiment import ROOT, FIXTURES, load_log


def call(*args, input_data=None, cwd=ROOT):
    return subprocess.run(
        [sys.executable, "-B", *args],
        cwd=cwd,
        env={**os.environ, "PYTHONUTF8": "1"},
        input=input_data,
        capture_output=True,
        timeout=45,
    )


def test_archive_without_installed_packages(tmp_path):
    # Reproduce the quick check with only code/ and the Python standard library.
    copy = tmp_path / "code"
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".venv", "venv"))
    p = call("-S", "code/evidence.py", cwd=tmp_path)
    assert p.returncode == 0, p.stderr
    assert b"207 + 104 = 311" in p.stdout
    assert b"192 selections" in p.stdout


def test_explanation_does_not_enter_the_agent_message():
    raw = (FIXTURES / "order1.txt").read_bytes()
    p = call("inspect_log.py", "-", "--task", "shipping", "--explain", input_data=raw)
    assert p.returncode == 0
    info = json.loads(p.stderr)
    assert info["selected"] == [3]
    assert [c["score"] for c in info["candidates"]] == [0, 0, 1]
    assert info["tokens"] == tokens(p.stdout.decode()) == 69
    assert p.stdout.decode() == load_log(FIXTURES / "order1.txt").show([3])


@pytest.mark.parametrize(
    "args",
    [
        ("--read", "0"),
        ("--read", "8"),
        ("--cap", "-1"),
        ("absent.txt", "--task", "a"),
        ("fixtures/order1.txt",),
    ],
)
def test_invalid_cli_fails_cleanly(args):
    p = call("inspect_log.py", *args)
    assert p.returncode == 2
    assert b"Traceback" not in p.stderr and not p.stdout


def test_budget_explains_rejection_and_fallback():
    log = load_log(FIXTURES / "order1.txt")
    result = log.decide("reward shipping", 109)
    assert result.next_size == 110 and result.selected == [1]
    assert log.decide("shipping", 27).reason == "directory_too_large"
    assert log.decide("运费").reason == "no_match"


@pytest.mark.parametrize(
    "old,new",
    [
        ("3 failed in", "3 failed, 1 error in"),
        ("test_cart.py:5:", "test_cart.py:5: in test_indirect\n    helper()\nlib.py:15:"),
        ("test_shipping_threshold - assert", "test_wrong - assert"),
        ("3 failed in", "--- Captured stdout call ---\nmessage\n3 failed in"),
        ("3 failed in 0.06s", "3 failed in 0.06s\npartial second run"),
        ("test_shipping_threshold", "test_reward_points"),
    ],
)
def test_unsupported_trace_keeps_original(old, new):
    raw = load_log(FIXTURES / "order1.txt").raw
    assert old in raw
    text = raw.replace(old, new)
    result = FailureLog.parse(text, 1).decide("shipping")
    assert result.reason == "unsupported_log"
    assert result.message == "exit=1\n" + text


def test_duplicate_or_omitted_conditions_are_rejected():
    with pytest.raises(ValueError, match="missing or duplicate"):
        evidence.check_matrix([{"a": "X"}, {"a": "X"}], ("a",), (["X", "Y"],), "example")


def test_modified_observation_is_detected(tmp_path, monkeypatch):
    source = evidence.RESULTS / "pilot"
    target = tmp_path / "pilot"
    target.mkdir()
    sessions = evidence.load(source / "sessions.json")
    sessions["N2"]["events"][1]["tokens"] += 1
    (target / "sessions.json").write_text(json.dumps(sessions), encoding="utf-8")
    (target / "results.json").write_bytes((source / "results.json").read_bytes())
    monkeypatch.setattr(evidence, "RESULTS", tmp_path)
    with pytest.raises(ValueError, match="N2: cost mismatch"):
        evidence.check_pilot()
