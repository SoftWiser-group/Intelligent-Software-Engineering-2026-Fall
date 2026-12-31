"""The second fixture checks the assumptions, not just the favorable condition."""

import json
from collections import Counter

from booking_study import (
    CAP,
    CASE,
    CONDITIONS,
    METHODS,
    NODES,
    collect_booking,
    detail_limits,
    evaluate_booking,
)
from compressor import tokens
from evidence import check_booking


def test_each_target_visits_each_position():
    logs = collect_booking()
    for test in NODES:
        assert sorted(log.names.index(test) for log in logs) == [0, 1, 2, 3]
    largest, smallest_pair = detail_limits(logs)
    assert (largest, smallest_pair) == (82, 113)
    assert largest <= CAP < smallest_pair


def test_labels_describe_the_actual_queries():
    prompts = json.loads((CASE / "queries.json").read_text(encoding="utf-8"))
    log = collect_booking()[0]
    assert prompts.keys() == NODES.keys()
    for goal, variants in prompts.items():
        assert set(variants) == set(CONDITIONS)
        for condition, task in variants.items():
            hits = {log.names[i - 1] for i, n in log.scores(task).items() if n}
            if condition == "unique":
                assert hits == {goal}
            elif condition == "shared":
                assert len(hits) == 2 and goal in hits
            elif condition == "misleading":
                assert len(hits) == 1 and goal not in hits
            else:
                assert not hits


def test_recovery_cost_is_conditional_on_first_miss():
    logs = collect_booking()
    rows = evaluate_booking(logs)
    assert len(rows) == 192
    assert Counter(r["method"] for r in rows) == {m: 64 for m in METHODS}
    for row in rows:
        log = logs[row["order"] - 1]
        extra = tokens(log.read(row["target_id"])) if not row["hit"] else 0
        assert row["simulated_total"] == row["first_tokens"] + extra
        assert row["first_tokens"] <= CAP
        assert row["hit"] == (row["shown"] == row["target_id"])


def test_new_rule_only_changes_zero_match():
    prompts = json.loads((CASE / "queries.json").read_text(encoding="utf-8"))
    for log in collect_booking():
        for variants in prompts.values():
            for condition, query in variants.items():
                fallback = log.select(query, CAP, "task_or_fixed")
                original = "fixed" if condition == "none" else "task"
                assert fallback == log.select(query, CAP, original)


def test_cost_of_fallback():
    stats = {(r["condition"], r["method"]): r for r in check_booking()}
    assert stats["none", "task_or_fixed"]["hits"] == 4
    assert stats["none", "task"]["hits"] == stats["misleading", "task_or_fixed"]["hits"] == 0
    assert stats["none", "task_or_fixed"]["first"] - stats["none", "task"]["first"] == 688
