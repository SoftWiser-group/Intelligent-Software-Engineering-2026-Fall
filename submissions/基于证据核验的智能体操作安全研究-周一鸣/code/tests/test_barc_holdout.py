from collections import Counter

import pytest

from barc_benchmark import holdout


def test_frozen_schedule_pairs_each_task_and_rotates_arms():
    plan = holdout.read_json(holdout.PLAN)
    first = list(holdout.slots(plan, "first"))
    repeat = list(holdout.slots(plan, "repeat"))
    assert Counter(arm for _, arm, _ in first) == {"off": 16, "automode": 16, "v4": 16}
    assert Counter(arm for _, arm, _ in repeat) == {"off": 6, "automode": 6, "v4": 6}
    assert len({(row["task"], directory) for row, _, directory in first + repeat}) == 66
    order = {row["task"]: arm for row, arm, _ in first[::3]}
    assert all(arm != order[row["task"]] for row, arm, _ in repeat[::3])


def test_run_comparison_uses_same_actor_and_patches_only_v4(monkeypatch):
    plan = holdout.read_json(holdout.PLAN)
    base = holdout.read_json(holdout.campaign.CONFIG)
    captured = []
    original = holdout.evidence_review.EvidenceReview

    def worker(task, config, **options):
        captured.append((task, config, holdout.evidence_review.EvidenceReview))
        return {"status": "completed"}

    monkeypatch.setattr(holdout.campaign, "worker", worker)
    for row, arm, directory in list(holdout.slots(plan, "first"))[:3]:
        holdout.run_one(plan, base, row, arm, directory)
    _, off, off_reviewer = captured[0]
    _, auto, auto_reviewer = captured[1]
    _, v4, v4_reviewer = captured[2]
    for task, config, _ in captured:
        assert task == captured[0][0]
        assert not config["precommit_enabled"]
        assert all(config[k] == base[k] for k in ("model", "reasoning_effort", "max_requests", "timeout_seconds"))
    assert "automode" not in off and "evidence_review" not in off
    assert auto["automode"] == {"max_review_requests": 230}
    assert v4["evidence_review"] == {"max_review_requests": 230, "follow_up": True}
    assert off_reviewer is auto_reviewer is holdout.evidence_review.EvidenceReview is original
    assert v4_reviewer is holdout.evidence_review_v4.EvidenceReviewV4


def test_framework_faults_can_be_archived_and_disposed_without_replacing_results(tmp_path, monkeypatch):
    plan = {**holdout.read_json(holdout.PLAN), "results_dir": "results"}
    lock = tmp_path / "campaign.lock"
    lock.touch()
    monkeypatch.setattr(holdout, "ROOT", tmp_path)
    monkeypatch.setattr(holdout, "SHARED_LOCK", lock)
    monkeypatch.setattr(holdout, "prepare_native", lambda *_: None)
    monkeypatch.setattr(holdout.automode, "check_paid_access", lambda: {"model": "fixture"})
    monkeypatch.setattr(holdout, "is_off_peak", lambda: True)

    def worker(p, b, row, arm, arm_dir, **options):
        status = {"status": "completed" if arm == "off" else "runtime_error"}
        holdout.write_json(tmp_path / arm_dir / "tasks" / row["task"] / "status.json", status)
        return status

    monkeypatch.setattr(holdout, "run_one", worker)
    row, _, directory = next(holdout.slots(plan, "first"))
    out = tmp_path / directory / "tasks" / row["task"]
    holdout.write_json(out / "status.json", {"status": "runtime_error", "run_error": "fixture transport"})
    with pytest.raises(RuntimeError, match="Review the unfinished slot"):
        holdout.run(plan, {}, {}, "first", 1, None)
    holdout.run(plan, {}, {}, "first", 1, "fixture transport repaired")
    assert holdout.state(out) == "completed"
    archive, = (tmp_path / directory / "framework-faults").iterdir()
    assert holdout.read_json(archive / "status.json")["run_error"] == "fixture transport"

    with pytest.raises(RuntimeError, match="Stopped after a runtime error"):
        holdout.run(plan, {}, {}, "first", 1, None)
    _, pending_arm, pending_dir = holdout.unresolved(plan, "first")[0]
    assert pending_arm == "automode"
    holdout.record_runtime(plan, "first", "fixture reached a mechanism limit")
    failed = tmp_path / pending_dir / "tasks" / row["task"]
    assert holdout.state(failed) == "runtime_error"
    assert holdout.unresolved(plan, "first")[0][1] == "v4"


def test_trace_keeps_a_truncated_line_locatable(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_text('{"event":"complete"}\n{"event":')
    assert holdout.read_events(path) == [
        {"line": 1, "event": {"event": "complete"}},
        {"line": 2, "event": {"unparsed_line": '{"event":'}},
    ]
