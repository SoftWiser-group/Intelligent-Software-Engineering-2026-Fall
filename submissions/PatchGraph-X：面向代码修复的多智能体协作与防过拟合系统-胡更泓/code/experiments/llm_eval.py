"""Apply only limited, reviewed pure-Python edits to the built-in task repositories."""
import ast
import csv
import json

from src.orchestrator import PatchGraphX, same_suite
from src.repair_engine import BaseRepairBackend, PatchCandidate, compute_diff_stats
from src.sandbox import RepoSandbox


CALLS = set("abs all any bool dict enumerate float int isinstance len list map max min range reversed round set sorted str sum tuple zip".split())
ATTRS = set("_d append casefold copy count endswith get index items join keys lower lstrip replace rstrip sort split splitlines startswith strip upper values".split())


def validate(before, after, symbol=None):
    """Narrow edits to existing function bodies. Not a general-purpose security sandbox."""
    if not isinstance(after, str) or len(after) > 5000:
        return False
    try:
        old, new = ast.parse(before), ast.parse(after)
        compile(new, "<patch>", "exec")
    except (SyntaxError, ValueError, TypeError, RecursionError):
        return False

    def skeleton(tree, reference):
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                reference[node.name] = [ast.dump(s) for s in node.body]
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                node.body = []
        return ast.dump(tree)
    for node in ast.walk(new):
        if isinstance(node, (ast.Import, ast.With, ast.Global, ast.Nonlocal, ast.Lambda,
                             ast.AsyncFunctionDef, ast.AsyncWith, ast.NamedExpr)):
            return False
        if isinstance(node, ast.ImportFrom) and node.module not in ("service", "engine"):
            return False
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            return False
        if isinstance(node, ast.Attribute) and node.attr not in ATTRS:
            return False
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id not in CALLS:
                return False
            if not isinstance(node.func, (ast.Name, ast.Attribute)):
                return False
        if isinstance(node, ast.Pow):
            return False
    a, b = {}, {}
    if skeleton(old, a) != skeleton(new, b) or a.keys() != b.keys():
        return False
    diffs = [k for k in a if a[k] != b[k]]
    return bool(diffs) and (not symbol or diffs == [symbol.split(".")[-1]])


class Guided(BaseRepairBackend):
    def __init__(self, task, client):
        self.task = {k: task[k] for k in ("issue_title", "issue_body", "task_id")}
        self.client = client
        self.log = []

    def prepare_round(self, files, targets, failed_ids, iteration):
        hints = {"failed_public_ids": failed_ids, "targets": [
            dict(file=t.file_path, symbol=t.qualname, lines=t.lines, score=t.score)
            for t in targets]}
        raw = self.client.call(self.task, "graph", iteration + 1, files, hints)
        self.candidates = {}
        seen = set()
        proposals = raw.get("candidates", []) if isinstance(raw, dict) else []
        if not isinstance(proposals, list):
            proposals = []
        for i, item in enumerate(proposals[:3]):
            if not isinstance(item, dict):
                continue
            path, name, src = (item.get(key) for key in ("file", "symbol", "source"))
            target = next((t for t in targets if (t.file_path, t.qualname) == (path, name)), None)
            if not target or not validate(files[path], src, name) or (path, src) in seen:
                continue
            seen.add((path, src))
            changes, diff = compute_diff_stats(files[path], src, path)
            tag = f"llm_r{iteration+1}_c{i+1}"
            candidate = PatchCandidate(path, src, tag, changes, diff)
            self.candidates.setdefault((path, tuple(target.lines)), []).append(candidate)
        self.log.append(dict(round=iteration+1, proposed=len(proposals), accepted=len(seen),
                             **hints))

    def generate_candidates(self, file_path, full_source, target_lines, **kwargs):
        return self.candidates.get((file_path, tuple(target_lines)), [])


def direct_eval(task, proposal):
    files = task["files"]
    changes = proposal.get("files") if isinstance(proposal, dict) else None
    result = dict(public=False, holdout=False, valid=False, diff="", tested=0,
                  checkpoints=0, reranks=0, trace=[])
    if not isinstance(changes, dict) or not changes:
        return result
    for name, src in changes.items():
        if name not in files or name.startswith(("test_", "holdout")) or not validate(files[name], src):
            return result
    repo = RepoSandbox(files)
    try:
        before = repo.run_tests()
        if not before.failed_ids:
            raise RuntimeError("Missing initial failure")
        diffs = []
        for name, src in changes.items():
            repo.commit_checkpoint(name, src)
            diffs.append(compute_diff_stats(files[name], src, name)[1])
        public = repo.run_tests()
        result.update(valid=True, tested=1, diff="\n".join(diffs),
                      public=public.passed and same_suite(before, public))
        result["trace"].append(dict(node="Public", failed=sorted(public.failed_ids),
                                    passed=sorted(public.passed_ids)))
        if result["public"]:
            repo.apply_patch("holdout_eval.py", task["holdout_tests"])
            h = repo.run_tests("holdout_eval.py")
            if not h.total_tests:
                raise RuntimeError("Holdout did not complete")
            result["holdout"] = h.passed
            result["trace"].append(dict(node="Holdout", failed=sorted(h.failed_ids),
                                        passed=sorted(h.passed_ids)))
        return result
    finally:
        repo.cleanup()


def evaluate(task, direct, client):
    baseline = direct_eval(task, direct)
    backend = Guided(task, client)
    agent = PatchGraphX("DeepSeek-Flash + PatchGraph-X", max_iters=4, semantic_cv=True,
                        backend=backend)
    res = agent.solve(task)
    graph = dict(public=res.plausible_fix, holdout=res.true_fix, valid=res.candidates_tested > 0,
                 tested=res.candidates_tested, checkpoints=res.checkpoints_committed,
                 reranks=sum(e.get("k_candidates", 0) > 1 for e in res.trace_log),
                 diff=res.selected_diff, trace=res.trace_log, rounds=backend.log)
    return dict(task_id=task["task_id"], dimension=task["dimension"], direct=baseline, graph=graph)


def summarize(results, records, root, live):
    rows = []
    for obj in results:
        tid = obj["task_id"]
        for arm in ("direct", "graph"):
            x = obj[arm]
            calls = [v for v in records.values() if v["task_id"] == tid and v["arm"] == arm]
            row = dict(task_id=tid, dimension=obj["dimension"], arm=arm,
                       calls=len(calls), overfit=int(x["public"] and not x["holdout"]))
            row.update({k: int(x[k]) for k in ("valid", "public", "holdout", "tested",
                                               "checkpoints", "reranks")})
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                row[key] = sum(c["usage"][key] for c in calls)
            rows.append(row)
    def totals(group):
        return {k: sum(r[k] for r in group) for k in list(rows[0])[3:]}
    summary = dict(model="DeepSeek-Flash", tasks=len(results))
    for arm in ("direct", "graph"):
        group = [r for r in rows if r["arm"] == arm]
        summary[arm] = totals(group)
        summary[arm]["by_dimension"] = {
            d: totals([r for r in group if r["dimension"] == d])
            for d in dict.fromkeys(r["dimension"] for r in group)}
        print(arm, totals(group))
    data = {"summary": summary, "traces": {x["task_id"]: x for x in results}}
    if not live:
        for name, obj in data.items():
            if json.loads((root / (name+".json")).read_text(encoding="utf-8")) != obj:
                raise ValueError(name + " replay mismatch")
        with (root / "per_task.csv").open(encoding="utf-8", newline="") as f:
            if list(csv.DictReader(f)) != [{k: str(v) for k, v in r.items()} for r in rows]:
                raise ValueError("per_task replay mismatch")
        print("Offline replay matches the saved results.")
        return
    for name, obj in data.items():
        (root / (name+".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n",
                                           encoding="utf-8")
    with (root / "per_task.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
