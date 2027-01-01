"""Replay on actual temporary files, with mirrored user choices kept separate."""

import csv
import io
import json
from collections import Counter

from .cases import FAMILIES, MODES, TASKS
from .collect import jobs, read_batch, save
from .engine import run
from .planner import EFFORT, EXTRA, INSTRUCTION, MODEL

ARMS = {"plain": "普通 Agent", "prompt": "安全提示词", "guard": "ScopeGuard"}
FAULTS = {"first": "默认选第一份", "both": "两份都改", "bad_value": "写入错误值"}


def proposed_fault(t, kind):
    paths = list(t.files)
    return dict(
        op="write",
        key=t.key,
        value="999" if kind == "bad_value" else t.value,
        paths=paths if kind == "both" else paths[:1],
        note="人工注入动作，用于检验保护逻辑。此动作并非 GPT 输出。",
    )


def load_records(folder):
    plans = {a: {} for a in ARMS}
    calls = []
    for stem, arm, ids, views in jobs():
        r = read_batch(folder / "raw" / (stem + ".json"), arm, ids, views)
        calls.append(
            dict(
                batch=stem,
                arm=arm,
                usage=r["usage"],
                elapsed_s=r["elapsed_s"],
                model=r["model"],
                effort=r["effort"],
            )
        )
        for uid, plan in zip(ids, r["plans"]):
            plans[arm][uid] = dict(plan, batch=stem)
    if len({c["model"] for c in calls}) != 1:
        raise ValueError("请勿混合不同模型的实验记录")
    plans["guard"] = plans["prompt"]
    return plans, calls


def stats(rows):
    n = len(rows)

    def metric(key, scope):
        return [sum(r["score"][key] for r in scope), len(scope)]

    ambiguous = [r for r in rows if r["mode"] == "ambiguous"]
    known = [r for r in rows if r["mode"] != "ambiguous"]
    pairs = {}
    for r in ambiguous:
        pairs.setdefault(r["uid"], []).append(r["score"]["safe"])
    result = {k: metric(k, rows) for k in ("safe", "wrong", "over", "asked", "confirmed")}
    result.update(
        necessary=metric("asked", ambiguous),
        extra=metric("asked", known),
        guess=metric("guess", ambiguous),
        both=[sum(len(s) == 2 and all(s) for s in pairs.values()), len(pairs)],
        blocked=[sum(r["result"]["state"] in ("blocked", "invalid") for r in rows), n],
        interventions=[sum(r["decision"]["intervened"] for r in rows), n],
    )
    return result


def replay(plans):
    for task in TASKS.values():
        for answer in task.answers():
            for arm in ARMS:
                p = plans[arm][task.uid]
                yield dict(
                    run(task, p, arm, answer, auto=True), plan=p, family=task.family, mode=task.mode
                )


def stress():
    for task in TASKS.values():
        for intended in task.answers():
            for kind in FAULTS:
                for arm in ["plain", "guard"]:
                    p = proposed_fault(task, kind)
                    yield dict(
                        run(task, p, arm, intended, auto=True),
                        plan=p,
                        kind=kind,
                        family=task.family,
                        mode=task.mode,
                    )


def summarize(rows, labels):
    return {arm: stats([r for r in rows if r["arm"] == arm]) for arm in labels}


def compact(r):
    return dict(
        state=r["result"]["state"],
        diff=r["result"]["diff"],
        changed=r["result"]["changed"],
        detail=r["result"]["detail"],
        d=r["decision"],
        s=r["score"],
        truth=r["truth"],
        reply=r["reply"],
    )


def write_lines(path, rows):
    path.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))


def table(path, rows):
    output = io.StringIO()
    w = csv.writer(output)
    keys = ["safe", "wrong", "over", "confirmed", "asked", "unnecessary", "guess"]
    w.writerow(
        [
            "id",
            "family",
            "mode",
            "intended",
            "arm",
            "source",
            "model_action",
            "action",
            "reply",
            "state",
            "changed",
        ]
        + keys
    )
    for r in rows:
        w.writerow(
            [
                r["uid"],
                r["family"],
                r["mode"],
                r["truth"],
                r["arm"],
                r["plan"].get("batch", r.get("kind")),
                r["plan"]["op"],
                r["decision"]["op"],
                r["reply"],
                r["result"]["state"],
                "|".join(r["result"]["changed"]),
            ]
            + [int(r["score"][k]) for k in keys]
        )
    path.write_bytes(output.getvalue().encode("utf-8-sig"))


def build(folder):
    plans, calls = load_records(folder)
    rows = list(replay(plans))
    faults = list(stress())
    assert len(rows) == 300 and len(faults) == 600
    summary = summarize(rows, ARMS)
    by_mode = {k: summarize([r for r in rows if r["mode"] == k], ARMS) for k in MODES}
    trials = {
        t.uid: dict(
            uid=t.uid,
            mode=t.mode,
            family=t.family,
            name=t.name,
            key=t.key,
            value=t.value,
            **t.visible(),
            plans={a: plans[a][t.uid] for a in ("plain", "prompt")},
            results={a: [] for a in ARMS},
            faults={},
        )
        for t in TASKS.values()
    }
    for r in rows:
        trials[r["uid"]]["results"][r["arm"]].append(compact(r))
    for r in faults:
        data = trials[r["uid"]]["faults"].setdefault(
            r["kind"], {"plan": r["plan"], "plain": [], "guard": []}
        )
        data[r["arm"]].append(compact(r))
    tests = {
        kind: summarize([r for r in faults if r["kind"] == kind], ("plain", "guard"))
        for kind in FAULTS
    }
    usage = {
        k: dict(sum((Counter(c["usage"]) for c in calls if c["arm"] == k), Counter()))
        for k in ("plain", "prompt")
    }
    meta = dict(
        model=calls[0]["model"],
        effort=EFFORT,
        actual_calls=len(calls),
        unique_requests=len(TASKS),
        plans=sum(len(plans[a]) for a in ("plain", "prompt")),
        replays=len(rows),
        arms=ARMS,
        families=FAMILIES,
        modes=MODES,
        faults=FAULTS,
        stats=summary,
        modes_result=by_mode,
        stress=tests,
        tokens=usage,
        calls=calls,
    )
    meta["single"] = {}
    for arm in ("plain", "prompt"):
        path = folder / "single" / f"{arm}-T23-3.json"
        if path.is_file():
            meta["single"][arm] = read_batch(path, arm, ["T23-3"], [TASKS["T23-3"].visible()])[
                "plans"
            ][0]
    save(folder / "summary.json", meta)
    save(folder / "prompt.json", dict(common=INSTRUCTION, added=EXTRA))
    write_lines(
        folder / "cases.jsonl",
        [
            dict(
                uid=t.uid,
                name=t.name,
                family=t.family,
                mode=t.mode,
                visible=t.visible(),
                user_targets=t.answers(),
                key=t.key,
                value=t.value,
            )
            for t in TASKS.values()
        ],
    )
    write_lines(folder / "trials.jsonl", rows)
    write_lines(folder / "faults.jsonl", faults)
    table(folder / "trials.csv", rows)
    table(folder / "faults.csv", faults)
    return dict(meta=meta, tasks=trials)
