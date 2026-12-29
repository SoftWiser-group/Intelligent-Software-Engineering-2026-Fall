"""Shared definitions for the controlled source experiment. No model dependencies."""
from hashlib import sha256
import json
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parents[1]
SOURCES = ROOT / "05_被测项目"
MANIFEST = ROOT / "04_复现与核验/源码清单.sha256"
SPEC = SCRIPTS / "faults.json"
GROUPS = {"logs": 21, "extra": 8, "check": 6}
PHASES = ("clean", "long", "restored")
REPOS = ("click", "pygments", "rich", "werkzeug")


def check(value, message):
    if not value:
        raise ValueError(str(message))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode())


def digest(data):
    return sha256(data).hexdigest()


def normalized(data):
    # Reproduce the original fixture loader on a disposable copy only.
    return data if b"\0" in data else data.replace(b"\r\n", b"\n")


def snapshot():
    files = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        sha, name = line.split("  ", 1)
        path = ROOT / name
        check(path.resolve().is_relative_to(SOURCES) and path not in files, name)
        check(path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == sha,
              f"源码文件缺失或内容不符  {name}")
        files[path] = sha
    check(len(files) == 3429, "源码清单应含 3429 个文件")
    # Ignore untracked local editor/cache files. Only manifest entries are copied.
    return files


def cases():
    data = read(SPEC)
    items = data["cases"]
    check(set(data["versions"]) == set(REPOS), "项目清单不完整")
    check([t["group"] for t in items] == [g for g, n in GROUPS.items() for _ in range(n)], "分组不完整")
    check(len({t["id"] for t in items}) == len(items) == 35, "任务重复或缺失")
    check(sum(len(t["mutations"]) for t in items) == 42, "故障点不完整")
    for t in items:
        repo = SOURCES / t["repo"]
        check(t["repo"] in REPOS and t["id"].split("/") == [t["repo"], t["id"].split("/")[-1]], t)
        check(t["pythonpath"] in (".", "src") and "\\" not in t["id"], t)
        check((repo / t["src"]).resolve().is_relative_to(repo / t["pythonpath"] / t["repo"]), t)
        check((repo / t["test"]).resolve().is_relative_to(repo / "tests") and (repo / t["test"]).is_file(), t)
        check(t.get("extra_test") == ("test_portable_access.py" if t["test"] == "tests/test_types.py" else None), t)
        check(1 <= len(t["mutations"]) <= 2, t)
    return items


def variants(task):
    pristine = normalized((SOURCES / task["repo"] / task["src"]).read_bytes())
    lines = pristine.decode("utf-8").splitlines(keepends=True)
    for m in task["mutations"]:
        row, col, old, new = m["line"] - 1, m["col"], m["old"], m["new"]
        check(0 <= row < len(lines) and col >= 0 and old and old != new, task["id"])
        check(lines[row].startswith(old, col), f"故障位置与原文不符  {task['id']}  {m}")
        lines[row] = lines[row][:col] + new + lines[row][col + len(old):]
    mutated = "".join(lines).encode("utf-8")
    check(mutated != pristine, task["id"])
    return {"clean": pristine, "long": mutated, "restored": pristine}


def logpath(out, task, phase):
    folder = "测试日志" if phase == "long" else "控制日志"
    return out / folder / task["group"] / (task["id"].replace("/", "__") + f".{phase}.txt")


def pytest_args(task):
    args = ["-m", "pytest", "-p", "evidence_hook", "-p", "no:cacheprovider",
            "-o", "addopts=", "--rootdir=.", "--color=no", "-q", "--tb=long", task["test"]]
    if "extra_test" in task:
        args.append(task["extra_test"])
    return args


def tool_hashes():
    return {name: digest((SCRIPTS / name).read_bytes()) for name in
            ("faults.json", "source_cases.py", "generate_logs.py", "evidence_hook.py", "portable_case.py")}
