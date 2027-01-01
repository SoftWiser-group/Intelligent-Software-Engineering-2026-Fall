"""Serial collection. A failed call stops the run; re-run to resume."""

import argparse
import hashlib
import json
from pathlib import Path

from .cases import TASKS, batches
from .planner import EFFORT, LIVE_MODEL, MODEL, ROOT, infer, prompt_for, validate


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    tmp.replace(path)


def jobs():
    for n, ids in enumerate(batches(), 1):
        for arm in ("plain", "prompt"):
            views = [TASKS[i].visible() for i in ids]
            yield f"{arm}-{n:02}", arm, ids, views


def read_batch(path, arm, ids, views):
    record = json.loads(path.read_text(encoding="utf8"))
    digest = hashlib.sha256(prompt_for(views, arm == "prompt").encode()).hexdigest()
    if record["model"] not in {MODEL, LIVE_MODEL} or (
        record["effort"],
        record["prompt_sha256"],
        record["ids"],
        record["arm"],
    ) != (EFFORT, digest, ids, arm):
        raise ValueError(f"缓存不匹配 {path}，请另选输出目录")
    if "raw_message" in record and record["plans"] != json.loads(record["raw_message"])["plans"]:
        raise ValueError(f"响应和计划不符 {path}")
    validate(record["plans"], len(ids))
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    ap.add_argument("--limit", type=int, help="仅采集前 N 批，包含已有记录")
    ap.add_argument("--single", action="store_true", help="单独复查 T23-3，保留主实验所有记录")
    args = ap.parse_args()
    if args.single:
        uid = "T23-3"
        views = [TASKS[uid].visible()]
        for arm in ("plain", "prompt"):
            path = args.out / "single" / f"{arm}-{uid}.json"
            if not path.exists():
                save(
                    path,
                    dict(
                        infer(views, arm == "prompt"),
                        arm=arm,
                        ids=[uid],
                    ),
                )
            print(arm, read_batch(path, arm, [uid], views)["plans"])
        return
    for i, (stem, arm, ids, views) in enumerate(jobs(), 1):
        if args.limit and i > args.limit:
            break
        path = args.out / "raw" / (stem + ".json")
        if not path.exists():
            print("start", stem, len(ids), flush=True)
            record = infer(views, arm == "prompt")
            record.update(arm=arm, ids=ids)
            save(path, record)
        result = read_batch(path, arm, ids, views)
        print("ok", stem, result["elapsed_s"], [p["op"] for p in result["plans"]], flush=True)


if __name__ == "__main__":
    main()
