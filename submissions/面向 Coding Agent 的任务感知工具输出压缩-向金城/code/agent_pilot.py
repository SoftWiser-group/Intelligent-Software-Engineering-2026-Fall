"""Restricted test/read/check interface used by the three-by-three repair pilot."""

import argparse
import ast
import json
import shutil
from pathlib import Path

from compressor import FailureLog, tokens
from experiment import CAP, ROOT, TASKS, load_log, pytest_run

RUNS = {
    "U7": ("shipping", "raw"),
    "N2": ("shipping", "fixed"),
    "B5": ("shipping", "task"),
    "L3": ("coupon", "task"),
    "C8": ("coupon", "raw"),
    "H6": ("coupon", "fixed"),
    "F9": ("reward", "fixed"),
    "R2": ("reward", "task"),
    "W4": ("reward", "raw"),
}
QUERIES = {
    "shipping": "修复购物车里运费计算不正确的问题 (shipping)。",
    "coupon": "修复购物车里优惠券计算不正确的问题 (coupon)。",
    "reward": "修复购物车里积分计算不正确的问题 (reward)。",
}
FUNCTIONS = {"shipping": "shipping_fee", "coupon": "coupon_total", "reward": "reward_points"}
TARGETS = {tag: test for test, (_, tag) in TASKS.items()}


def prepare(base):
    base.mkdir(parents=True, exist_ok=False)
    for run, (target, _) in RUNS.items():
        folder = base / run
        folder.mkdir()
        for name in ("cart.py", "test_cart.py"):
            shutil.copyfile(ROOT / name, folder / name)
        (folder / "task.txt").write_text(QUERIES[target], encoding="utf-8")


def check_change(folder, target):
    """Require unchanged tests, signatures and unrelated functions."""
    if (folder / "test_cart.py").read_bytes() != (ROOT / "test_cart.py").read_bytes():
        raise ValueError("The tests were modified.")
    a, b = [ast.parse((d / "cart.py").read_text(encoding="utf-8-sig")) for d in (ROOT, folder)]
    if ast.dump(a) == ast.dump(b):
        raise ValueError("No repair found.")
    for module in (a, b):
        selected = [
            f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == FUNCTIONS[target]
        ]
        if len(selected) != 1:
            raise ValueError("Expected exactly one target function.")
        selected[0].body = []
    if ast.dump(a) != ast.dump(b):
        raise ValueError("A change outside the target function was found.")


def verify_patch(folder, target):
    check_change(folder, target)
    shutil.copyfile(ROOT / "regression" / f"{target}.py", folder / "checks.py")
    out, rc = pytest_run(folder, "test_cart.py::" + TARGETS[target], "checks.py")
    (folder / "verified.txt").write_text(out, encoding="utf-8")
    return rc == 0 and "2 passed" in out


def observation(folder, action, number=None):
    target, policy = RUNS[folder.name]
    if (folder / "task.txt").read_text(encoding="utf-8-sig") != QUERIES[target]:
        raise ValueError("The task description differs from the prepared query.")
    if (folder / "test_cart.py").read_bytes() != (ROOT / "test_cart.py").read_bytes():
        raise ValueError("The tests were modified.")
    path = folder / "session.json"
    events = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    if action == "test":
        if events:
            raise ValueError("Initial test already run. Use read or check.")
        if (folder / "cart.py").read_bytes() != (ROOT / "cart.py").read_bytes():
            raise ValueError("Start with the original sample.")
        raw, rc = pytest_run(folder, "test_cart.py")
        log = FailureLog.parse(raw, rc)
        if log.names != list(TASKS):
            raise ValueError("Expected the three initial failures.")
        (folder / "before.txt").write_text(raw, encoding="utf-8")
        message = log.select(QUERIES[target], CAP, policy)[0]
    elif not events:
        raise ValueError("Run test before read or check.")
    elif action == "read":
        message = load_log(folder / "before.txt").read(number)
    elif action == "check":
        raw, rc = pytest_run(folder, "test_cart.py::" + TARGETS[target])
        (folder / "after.txt").write_text(raw, encoding="utf-8")
        message = "PASS" if rc == 0 and "1 passed" in raw else "FAIL"
    else:
        raise ValueError("Unknown action.")
    command = f"read {number}" if action == "read" else action
    events.append(dict(command=command, message=message, tokens=tokens(message)))
    path.write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding="utf-8")
    return message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("prepare", "test", "read", "check", "verify"):
        cmd = commands.add_parser(action)
        cmd.add_argument("folder", type=Path)
        if action == "read":
            cmd.add_argument("number", type=int)
    args = parser.parse_args()
    folder = args.folder.resolve()
    if args.action == "prepare":
        prepare(folder)
    elif folder.name not in RUNS or not (folder / "task.txt").is_file():
        parser.error("Pass a prepared session folder such as trial/N2.")
    elif args.action == "verify":
        if not verify_patch(folder, RUNS[folder.name][0]):
            raise SystemExit("Verification failed.")
        print("Target and regression tests passed.")
    else:
        message = observation(folder, args.action, getattr(args, "number", None))
        print(message)
        if args.action == "check" and message == "FAIL":
            raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, SyntaxError) as exc:
        raise SystemExit(str(exc)) from exc
