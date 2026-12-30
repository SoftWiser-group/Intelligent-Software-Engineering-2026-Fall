"""Offline diagnostics for the fixed live run. Never feeds results back to the generator."""
import argparse
import ast
import json
import textwrap
from itertools import combinations
from pathlib import Path

from benchmark.hardswe_bench40 import get_hardswe40_tasks
from experiments.audit_search import replay
from experiments.llm_eval import direct_eval, validate
from src.sandbox import RepoSandbox


def merge_method(source, symbol, snippet):
    cls, method = symbol.split(".")
    fragment = textwrap.dedent(snippet)
    nodes = ast.parse(fragment).body
    if len(nodes) != 1 or not isinstance(nodes[0], ast.FunctionDef) or nodes[0].name != method:
        raise ValueError("Expected a single matching method")
    matches = [node for item in ast.parse(source).body
               if isinstance(item, ast.ClassDef) and item.name == cls
               for node in item.body if isinstance(node, ast.FunctionDef) and node.name == method]
    target, = matches
    lines = source.splitlines(keepends=True)
    replacement = textwrap.indent(fragment.rstrip() + "\n", " " * target.col_offset)
    lines[target.lineno-1:target.end_lineno] = [replacement]
    after = "".join(lines)
    if not validate(source, after, symbol):
        raise ValueError("Unexpected method edit")
    return after


def audit(root):
    traces = json.loads((root / "traces.json").read_text(encoding="utf-8"))
    tasks = {t["task_id"]: t for t in get_hardswe40_tasks()}
    out = {"method_fragment": {}, "binary_search": {}}
    for tid in ("HSB-32", "HSB-36"):
        task = tasks[tid]
        graph = traces[tid]["graph"]
        if graph["public"]:
            continue
        # Apply exactly the last response's method to the stored checkpoint.
        files = replay(task["files"], graph["diff"])
        path = root / "calls" / f"{tid}-graph-{len(graph['rounds'])}.json"
        proposals = json.loads(path.read_text(encoding="utf-8"))["patch"]["candidates"]
        item = next(c for c in proposals if "." in c["symbol"])
        name = item["file"]
        files[name] = merge_method(files[name], item["symbol"], item["source"])
        changed = {k: v for k, v in files.items() if v != task["files"][k]}
        result = direct_eval(task, {"files": changed})
        out["method_fragment"][tid] = {"response": path.name, "result": result}
        print(tid, "fragment diagnostic, public/holdout:", result["public"], result["holdout"])

    for tid, module, func in [("HSB-25", "mod_a", "bsearch"), ("HSB-33", "core", "binary_search")]:
        task = tasks[tid]
        out["binary_search"][tid] = {}
        for arm in ("direct", "graph"):
            files = replay(task["files"], traces[tid][arm]["diff"])
            for name, src in files.items():
                if src != task["files"][name] and (
                        name.startswith("test_") or not validate(task["files"][name], src)):
                    raise ValueError("Unexpected replay edit")
            checks = ["import unittest", f"from {module} import {func} as search",
                      "class SearchAudit(unittest.TestCase):"]
            for n in range(6):
                for items in combinations(range(5), n):
                    for key in range(-1, 6):
                        expected = items.index(key) if key in items else -1
                        checks.append(f"    def test_{len(checks)}(self): "
                                      f"self.assertEqual(search({list(items)}, {key}), {expected})")
            repo = RepoSandbox(files)
            try:
                repo.apply_patch("extra.py", "\n".join(checks)+"\n")
                result = repo.run_tests("extra.py")
                if result.total_tests != 224:
                    raise ValueError("Incomplete audit")
                out["binary_search"][tid][arm] = dict(total=result.total_tests,
                                                      failed=sorted(result.failed_ids))
                print(tid, arm, len(result.failed_ids), "failures in 224 checks")
            finally:
                repo.cleanup()
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = audit(args.root)
    if args.write:
        (args.root / "diagnostics.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
