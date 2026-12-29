"""Validate all controls and independent pytest events using only the standard library."""
import argparse
from pathlib import Path
import re

from source_cases import (ROOT, MANIFEST, GROUPS, PHASES, cases, check, digest, logpath,
                          pytest_args, read, snapshot, tool_hashes, variants)


def verify_phase(out, task, phase, source, row, events):
    path = logpath(out, task, phase)
    log = path.read_bytes()
    check(row["task"] == task["id"] and row["label"] == phase and row["name"] == path.stem, path)
    check(row["sha256"] == digest(log) and row["source_sha256"] == digest(source), path)
    origin = (Path(task["pythonpath"]) / task["repo"] / "__init__.py").as_posix()
    check(len(events) and len({e["id"] for e in events}) == len(events), path)
    allowed = {task["test"], task.get("extra_test")}
    check(all(e["id"].split("::")[0] in allowed and
              ((e["when"] == "call" and e["status"] in ("passed", "failed")) or
               e["status"] == "skipped") for e in events), path)
    failures = [e for e in events if e["status"] == "failed"]
    skipped = [e["id"] for e in events if e["status"] == "skipped"]
    passed = sum(e["status"] == "passed" for e in events)
    check(row["evidence"] == failures and row["skipped"] == skipped, path)
    check(phase == "long" or not failures, f"原始或恢复测试失败  {path}")
    check(row["session"] == dict(package=task["repo"], origin=origin,
                                 module=task["src"], sha256=digest(source),
                                 collected=len(events), rc=int(bool(failures))), path)
    check((row["rc"], row["failed"], row["passed"]) == (int(bool(failures)), len(failures), passed), path)
    text = log.decode("utf-8")
    check(all(e[k] in text for e in failures for k in ("id", "loc", "msg")),
          f"原始报告中缺少失败标识、代码位置或错误消息  {path}")
    footer = text.strip().splitlines()[-1]
    totals = {k: int(n) for n, k in re.findall(r"(\d+) (failed|passed|skipped)\b", footer)}
    check(totals == {k: v for k, v in (("failed", len(failures)), ("passed", passed),
                                       ("skipped", len(skipped))) if v}, f"{path}  {footer}")
    reported = [line[7:] for line in text.splitlines() if line.startswith("FAILED ")]
    check(len(reported) == len(failures) and
          all(line.startswith(e["id"][:min(55, len(e["id"]))]) for line, e in zip(reported, failures)),
          f"失败事件顺序与日志不符  {path}")


def verify(out):
    files = snapshot()
    meta = read(out / "生成环境.json")
    check(meta["generators"] == tool_hashes() and meta["manifest_sha256"] == digest(MANIFEST.read_bytes()),
          "生成脚本或源码清单与记录不符")
    tasks = cases()
    check(meta["commands"] == {t["id"]: ["python", *pytest_args(t)] for t in tasks}, "测试入口不符")
    failures = []
    totals = 0
    for group, n in GROUPS.items():
        base = out / "控制日志" / group
        logs = read(out / "测试日志" / group / "index.json")
        controls = read(base / "index.json")
        events = read(base / "events.json")
        check((len(logs), len(controls), len(events)) == (n, 2*n, 3*n), group)
        for i, task in enumerate(t for t in tasks if t["group"] == group):
            versions = variants(task)
            phases = [controls[i*2], logs[i], controls[i*2+1]]
            runs = []
            for phase, row in zip(PHASES, phases):
                detail = events[row["name"]]
                verify_phase(out, task, phase, versions[phase], row, detail)
                totals += len(detail)
                runs.append([(e["id"], e["status"]) for e in detail])
            check(runs[0] == runs[2], f"原始与恢复结果不符  {task['id']}")
            check([k for k, _ in runs[0]] == [k for k, _ in runs[1]], f"测试清单变化  {task['id']}")
            # A runtime skip (e.g. absent LaTeX) may be preceded by a new fault.
            for (node, before), (_, after) in zip(runs[0], runs[1]):
                check(before == after or after == "failed", f"出现额外跳过项或无法解释的通过项  {node}")
            failures.append(logs[i]["failed"])
    print(f"源码 {len(files):,} 个文件  |  {len(tasks)} 个场景  |  {sum(len(t['mutations']) for t in tasks)} 处改动")
    print(f"已核验 105 次 pytest，共 {totals:,} 条用例记录。原始与恢复对照均无失败，跳过项一致。")
    print(f"注入后有失败 {sum(bool(n) for n in failures)} 份  |  全通过 {failures.count(0)} 份  |  {sum(failures)} 条失败事件")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT / "06_源码复现记录")
    verify(parser.parse_args().folder.resolve())
