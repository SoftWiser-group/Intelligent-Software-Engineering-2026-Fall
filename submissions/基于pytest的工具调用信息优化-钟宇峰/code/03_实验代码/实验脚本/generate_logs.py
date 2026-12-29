"""Generate 35 reports and 70 controls from the project's own tests, with no archived logs."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from source_cases import (SCRIPTS, SOURCES, MANIFEST, GROUPS, PHASES, cases, check, digest,
                          logpath, normalized, pytest_args, read, save, snapshot, tool_hashes, variants)


def copy_fixture(work, files):
    for src, expected in files.items():
        dst = work / src.relative_to(SOURCES)
        dst.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        check(digest(data) == expected, src)
        dst.write_bytes(normalized(data))
    for repo in work.iterdir():
        (repo / "evidence_hook.py").write_bytes((SCRIPTS / "evidence_hook.py").read_bytes())
    (work / "click/test_portable_access.py").write_bytes((SCRIPTS / "portable_case.py").read_bytes())


def run_phase(repo, task, phase, content, dest):
    source = repo / task["src"]
    source.write_bytes(content)
    record = repo / "pytest_events.jsonl"
    record.write_bytes(b"")
    module = Path(task["src"]).relative_to(task["pythonpath"]).with_suffix("")
    env = dict(os.environ, TEST_MODULE=".".join(module.parts), TEST_SOURCE=task["src"], PYTHONPATH=os.pathsep.join([str(repo / task["pythonpath"]), str(repo)]),
               PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_ADDOPTS="",
               RECORD=str(record), NO_COLOR="1", COLUMNS="100", PYTHONHASHSEED="0",
               SOURCE_ROOT=str(repo), TEST_PACKAGE=task["repo"], PYTHONIOENCODING="utf-8")
    command = [sys.executable, *pytest_args(task)]
    p = subprocess.run(command, cwd=repo, env=env, capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    log = (p.stdout + p.stderr).replace(sys.base_prefix + "/", "<PYTHON>/").encode()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(log)
    check(p.returncode in (0, 1) and record.stat().st_size, f"pytest 执行异常，详见 {dest}\n{p.stderr[-450:]}")
    events = [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()]
    session = events.pop()
    check(source.read_bytes() == content, task["id"])
    failures = [e for e in events if e["status"] == "failed"]
    skipped = [e["id"] for e in events if e["status"] == "skipped"]
    row = dict(task=task["id"], name=dest.stem, label=phase, rc=p.returncode,
               passed=sum(e["status"] == "passed" for e in events), failed=len(failures),
               skipped=skipped, evidence=failures, sha256=digest(log), source_sha256=digest(content),
               session=session)
    return row, events


def generate(out):
    print("核验四个项目的源码，准备一次性工作副本", flush=True)
    files = snapshot()
    tasks = cases()
    out.mkdir(parents=True, exist_ok=True)
    for subpath in ("测试日志", "控制日志", "运行轨迹", "生成环境.json"):
        check(not (out / subpath).exists(), f"请改用新的结果目录，已有 {out / subpath}")
    save(out / "生成环境.json", dict(python=platform.python_version(), system=platform.system(),
         machine=platform.machine(), pytest=importlib.metadata.version("pytest"),
         commands={task["id"]: ["python", *pytest_args(task)] for task in tasks},
         manifest_sha256=digest(MANIFEST.read_bytes()), generators=tool_hashes()))
    counts = []
    with tempfile.TemporaryDirectory(prefix="obsview-") as tmp:
        work = Path(tmp).resolve()
        copy_fixture(work, files)
        for group in GROUPS:
            logs, controls, events = [], [], {}
            for task in (item for item in tasks if item["group"] == group):
                repo = work / task["repo"]
                source = repo / task["src"]
                versions = variants(task)
                check(source.read_bytes() == versions["clean"], task["id"])
                status = []
                try:
                    for phase in PHASES:
                        dest = logpath(out, task, phase)
                        row, detail = run_phase(repo, task, phase, versions[phase], dest)
                        (logs if phase == "long" else controls).append(row)
                        events[row["name"]] = detail
                        status.append(row["failed"])
                        check(row["rc"] == int(bool(row["failed"])) and
                              (phase == "long" or not row["failed"]), f"控制或测试异常，请检查 {dest}")
                finally:
                    source.write_bytes(versions["clean"])
                counts.append(status[1])
                print(f"{len(counts):02d}/35  {task['id']:<35}  失败数 {status[0]} → {status[1]} → {status[2]}", flush=True)
            save(out / "测试日志" / group / "index.json", logs)
            save(out / "控制日志" / group / "index.json", controls)
            save(out / "控制日志" / group / "events.json", events)
    from verify_source import verify
    verify(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="empty destination for newly generated logs")
    generate(p.parse_args().folder.resolve())
