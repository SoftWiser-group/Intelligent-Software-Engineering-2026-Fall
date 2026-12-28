"""Stage 04: Extract zero-token-cost static risk features from C0 and build dataset CSV.

Extracts the 5 static risk features from initial code C0:
  1. cyclomatic_complexity : Sum of McCabe cyclomatic complexity across blocks (radon)
  2. loc                   : Source lines of code, excluding blanks/comments (radon)
  3. ast_max_depth         : Max control-flow block nesting depth (built-in ast)
  4. external_api_calls    : External module/library API call count (built-in ast)
  5. ruff_warnings         : Static lint/bug-pattern warning count (ruff)

Merges C0 generation logs (T0), C1 review logs (T1), evaluation labels (R0, R1), and
risk features into `data/dataset_{model}.csv` for offline RQ1~RQ3 analysis.
"""

from __future__ import annotations

import argparse
import ast
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import pandas as pd
from radon.complexity import cc_visit
from radon.raw import analyze as raw_analyze
from tqdm import tqdm

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import (  # noqa: E402
    DATA_DIR,
    load_bigcodebench_hard,
    load_jsonl,
    sanitize_model_tag,
)

# Control-flow statements that increase structural nesting depth
_NESTING_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.Try,
    ast.Match,
)
if hasattr(ast, "TryStar"):
    _NESTING_NODES = (*_NESTING_NODES, ast.TryStar)


def compute_cyclomatic_complexity(code: str) -> tuple[int, int]:
    """Return (total_cyclomatic_complexity, max_block_complexity) via radon."""
    try:
        blocks = cc_visit(code)
    except Exception:
        return 0, 0
    if not blocks:
        return 1, 1
    total_cc = sum(int(b.complexity) for b in blocks)
    max_cc = max(int(b.complexity) for b in blocks)
    return total_cc, max_cc


def compute_loc(code: str) -> tuple[int, int]:
    """Return (sloc, total_lines) via radon.raw.analyze."""
    total_lines = len(code.splitlines())
    try:
        raw_metrics = raw_analyze(code)
        return int(raw_metrics.sloc), int(raw_metrics.loc)
    except Exception:
        non_empty = sum(1 for ln in code.splitlines() if ln.strip() and not ln.strip().startswith("#"))
        return non_empty, total_lines


def compute_ast_max_depth(tree: ast.AST) -> int:
    """Compute maximum control-flow block nesting depth using built-in ast.

    Handles `elif` chains cleanly so `if ... elif ... elif ...` counts as depth 1
    rather than inflating depth per `elif` branch.
    """
    max_depth = 0

    def _visit(node: ast.AST, current_depth: int, inside_func: bool) -> None:
        nonlocal max_depth
        if current_depth > max_depth:
            max_depth = current_depth

        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.If):
                # Visit test & body at depth + 1
                next_depth = current_depth + 1
                if next_depth > max_depth:
                    max_depth = next_depth
                _visit(child.test, next_depth, inside_func)
                for stmt in child.body:
                    _visit(stmt, next_depth, inside_func)
                # Flatten elif chain: keep same depth level for chained ast.If in orelse
                orelse = child.orelse
                while len(orelse) == 1 and isinstance(orelse[0], ast.If):
                    elif_node = orelse[0]
                    _visit(elif_node.test, next_depth, inside_func)
                    for stmt in elif_node.body:
                        _visit(stmt, next_depth, inside_func)
                    orelse = elif_node.orelse
                for stmt in orelse:
                    _visit(stmt, next_depth, inside_func)
            elif isinstance(child, _NESTING_NODES):
                _visit(child, current_depth + 1, inside_func)
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                # Top-level task_func starts at depth 0; nested inner functions/classes add +1
                _visit(child, current_depth + (1 if inside_func else 0), True)
            else:
                _visit(child, current_depth, inside_func)

    _visit(tree, 0, False)
    return max_depth


def _get_root_name(node: ast.AST) -> str | None:
    """Extract the leftmost identifier of an attribute chain (e.g., `os.path.join` -> `'os'`)."""
    cur = node
    while isinstance(cur, ast.Attribute):
        cur = cur.value
    if isinstance(cur, ast.Name):
        return cur.id
    return None


def compute_external_api_calls(tree: ast.AST) -> tuple[int, int]:
    """Count external module/library API calls and imported modules via built-in ast.

    Tracks:
      - Direct calls on imported modules/aliases (e.g., `pd.read_csv`, `os.path.join`)
      - Calls to directly imported external symbols (e.g., `DataFrame(...)`, `quote(...)`)
      - 1-hop method calls on objects constructed from external calls (e.g.,
        `ftp = ftplib.FTP(...)` followed by `ftp.login(...)`, `df.dropna(...)`)
    """
    imported_modules: set[str] = set()
    imported_symbols: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name.split(".")[0]
                imported_modules.add(bound)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    continue
                bound = alias.asname or alias.name
                imported_symbols.add(bound)

    def _is_external_expr(expr: ast.AST, tracked_vars: set[str]) -> bool:
        if isinstance(expr, ast.Call):
            return _is_external_call(expr, tracked_vars)
        if isinstance(expr, ast.Attribute):
            root = _get_root_name(expr)
            return root in imported_modules or root in imported_symbols or root in tracked_vars
        if isinstance(expr, ast.Name):
            return expr.id in imported_modules or expr.id in imported_symbols or expr.id in tracked_vars
        return False

    def _is_external_call(call_node: ast.Call, tracked_vars: set[str]) -> bool:
        func = call_node.func
        if isinstance(func, ast.Name):
            return func.id in imported_symbols or func.id in imported_modules
        if isinstance(func, ast.Attribute):
            root = _get_root_name(func.value)
            if root in imported_modules or root in imported_symbols or root in tracked_vars:
                return True
            if isinstance(func.value, ast.Call):
                return _is_external_call(func.value, tracked_vars)
        return False

    # Pass 1: track variables bound to external objects (assignments & `with ... as var`)
    external_vars: set[str] = set()
    for _ in range(2):  # 2-pass fixpoint handles chained bindings like `fig, ax = plt.subplots(); ax.plot(...)`
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and _is_external_expr(node.value, external_vars):
                for tgt in node.targets:
                    for sub in ast.walk(tgt):
                        if isinstance(sub, ast.Name):
                            external_vars.add(sub.id)
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                if _is_external_expr(node.value, external_vars) and isinstance(node.target, ast.Name):
                    external_vars.add(node.target.id)
            elif isinstance(node, ast.With):
                for item in node.items:
                    if item.optional_vars is not None and _is_external_expr(item.context_expr, external_vars):
                        for sub in ast.walk(item.optional_vars):
                            if isinstance(sub, ast.Name):
                                external_vars.add(sub.id)

    # Pass 2: count all ast.Call nodes hitting external modules, symbols, or tracked receivers
    api_call_count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _is_external_call(node, external_vars):
            api_call_count += 1

    num_imports = len(imported_modules) + len(imported_symbols)
    return api_call_count, num_imports


def _resolve_ruff_binary() -> list[str]:
    """Find the ruff executable inside the active venv or PATH."""
    venv_ruff = Path(sys.executable).parent / ("ruff.exe" if sys.platform == "win32" else "ruff")
    if venv_ruff.exists():
        return [str(venv_ruff)]
    scripts_ruff = Path(sys.executable).parent / "Scripts" / "ruff.exe"
    if scripts_ruff.exists():
        return [str(scripts_ruff)]
    found = shutil.which("ruff")
    if found:
        return [found]
    return [sys.executable, "-m", "ruff"]


def compute_ruff_warnings(code: str, ruff_cmd: list[str]) -> tuple[int, str]:
    """Run ruff static analysis focusing on semantic/bug-risk rules (E, F, B; ignoring E501).

    Excludes pure whitespace formatting rules (W291/W292/W293) so warning counts reflect
    genuine defect/smell risk (unused/undefined names, bare excepts, bugbear smells).
    """
    if not code.strip():
        return 0, ""

    with tempfile.TemporaryDirectory(prefix="ruff_risk_") as tmpdir:
        src_file = Path(tmpdir) / "candidate.py"
        src_file.write_text(code.rstrip() + "\n", encoding="utf-8")

        proc = subprocess.run(
            [
                *ruff_cmd,
                "check",
                "--no-cache",
                "--output-format",
                "json",
                "--select",
                "E,F,B",
                "--ignore",
                "E501",
                str(src_file),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        stdout = (proc.stdout or "").strip()
        if not stdout:
            return 0, ""
        try:
            diagnostics = json.loads(stdout)
        except json.JSONDecodeError:
            return 0, ""

        codes = [str(d.get("code") or "SYNTAX") for d in diagnostics]
        return len(diagnostics), ",".join(codes)


def extract_risk_features(code: str, ruff_cmd: list[str]) -> dict[str, Any]:
    """Extract all 5 zero-token static risk features plus auxiliary metrics for C0."""
    sloc, total_lines = compute_loc(code)
    ruff_count, ruff_codes = compute_ruff_warnings(code, ruff_cmd)

    try:
        tree = ast.parse(code)
        syntax_valid = 1
    except SyntaxError:
        tree = None
        syntax_valid = 0

    if tree is not None:
        cc_total, cc_max = compute_cyclomatic_complexity(code)
        ast_depth = compute_ast_max_depth(tree)
        api_calls, num_imports = compute_external_api_calls(tree)
    else:
        cc_total, cc_max = 0, 0
        ast_depth = 0
        api_calls, num_imports = 0, 0

    return {
        "syntax_valid": syntax_valid,
        "cyclomatic_complexity": cc_total,
        "cc_max": cc_max,
        "loc": sloc,
        "total_lines": total_lines,
        "ast_max_depth": ast_depth,
        "external_api_calls": api_calls,
        "num_imports": num_imports,
        "ruff_warnings": ruff_count,
        "ruff_rule_codes": ruff_codes,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 04: Extract 5 static risk features from C0 and merge dataset CSV."
    )
    parser.add_argument(
        "--model",
        type=str,
        default="deepseek",
        help="Default model alias (backward-compatible with Phase 1).",
    )
    parser.add_argument(
        "--exp-tag",
        type=str,
        default=None,
        help="Experiment tag matching raw_c1_{exp_tag}, eval_{exp_tag}, dataset_{exp_tag}.csv (default: --model).",
    )
    parser.add_argument(
        "--c0-model",
        type=str,
        default=None,
        help="Source C0 model alias matching raw_c0_{c0_model}.jsonl (auto-inferred from C1/Eval metadata if omitted).",
    )
    parser.add_argument(
        "--c0-input",
        type=Path,
        default=None,
        help="Optional custom C0 JSONL path.",
    )
    parser.add_argument(
        "--c1-input",
        type=Path,
        default=None,
        help="Optional custom C1 JSONL path.",
    )
    parser.add_argument(
        "--eval-input",
        type=Path,
        default=None,
        help="Optional custom Eval JSONL path.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of tasks to process.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output CSV path (default: data/dataset_{exp_tag}.csv).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    exp_tag = sanitize_model_tag(args.exp_tag or args.model)

    c1_path = args.c1_input or (DATA_DIR / f"raw_c1_{exp_tag}.jsonl")
    eval_path = args.eval_input or (DATA_DIR / f"eval_{exp_tag}.jsonl")
    if not c1_path.exists():
        raise FileNotFoundError(f"Required C1 file not found: {c1_path}")
    if not eval_path.exists():
        raise FileNotFoundError(f"Required Eval file not found: {eval_path}")

    c1_records = load_jsonl(c1_path)
    eval_records = load_jsonl(eval_path)

    inferred_c0 = None
    for rec in c1_records:
        if rec.get("c0_model_alias"):
            inferred_c0 = sanitize_model_tag(str(rec["c0_model_alias"]))
            break
    if inferred_c0 is None:
        for rec in eval_records:
            if rec.get("c0_model_alias"):
                inferred_c0 = sanitize_model_tag(str(rec["c0_model_alias"]))
                break

    c0_tag = sanitize_model_tag(args.c0_model) if args.c0_model else (inferred_c0 or exp_tag)
    c0_path = args.c0_input or (DATA_DIR / f"raw_c0_{c0_tag}.jsonl")
    output_path = args.output or (DATA_DIR / f"dataset_{exp_tag}.csv")

    if not c0_path.exists():
        raise FileNotFoundError(f"Required C0 file not found: {c0_path}")

    tasks = load_bigcodebench_hard()
    c0_map = {r["task_id"]: r for r in load_jsonl(c0_path) if r.get("task_id")}
    c1_map = {r["task_id"]: r for r in c1_records if r.get("task_id")}
    eval_map = {r["task_id"]: r for r in eval_records if r.get("task_id")}

    merged_ids = [
        t["task_id"]
        for t in tasks
        if t["task_id"] in c0_map and t["task_id"] in c1_map and t["task_id"] in eval_map
    ]
    if args.limit is not None:
        merged_ids = merged_ids[: args.limit]

    ruff_cmd = _resolve_ruff_binary()
    rows: list[dict[str, Any]] = []

    print(
        f"[04_extract_risk] Exp: {exp_tag} | C0: {c0_path.name} ({c0_tag}) "
        f"| C1: {c1_path.name} | Eval: {eval_path.name} | Tasks: {len(merged_ids)}"
    )

    for task_id in tqdm(merged_ids, desc=f"Extracting risk features ({exp_tag})", unit="task"):
        c0 = c0_map[task_id]
        c1 = c1_map[task_id]
        ev = eval_map[task_id]

        c0_code = c0.get("extracted_code", "")
        feats = extract_risk_features(c0_code, ruff_cmd=ruff_cmd)

        r0_pass = int(ev["r0_pass"])
        r1_pass = int(ev["r1_pass"])
        review_gain = r1_pass - r0_pass  # +1: Fail->Pass, 0: unchanged, -1: Pass->Fail
        reasoning_text = c1.get("reasoning_content") or ""

        row = {
            "task_id": task_id,
            "model_alias": exp_tag,
            "exp_tag": exp_tag,
            "model_name": c0.get("model_name", c0_tag),
            "c0_model_alias": c1.get("c0_model_alias", c0_tag),
            "reviewer_model_alias": c1.get("reviewer_model_alias", c1.get("model_alias", exp_tag)),
            "reviewer_model_name": c1.get("reviewer_model_name", c1.get("model_name", exp_tag)),
            "reviewer_thinking": c1.get("reviewer_thinking", "disabled"),
            # Evaluation outcomes (R0, R1)
            "r0_pass": r0_pass,
            "r1_pass": r1_pass,
            "r0_status": ev.get("r0_status", ""),
            "r1_status": ev.get("r1_status", ""),
            "transition": ev.get("transition", ""),
            "review_gain": review_gain,
            "is_fail_to_pass": int(r0_pass == 0 and r1_pass == 1),
            "is_pass_to_fail": int(r0_pass == 1 and r1_pass == 0),
            "code_changed": int(bool(c1.get("code_changed", c0_code.strip() != c1.get("extracted_code", "").strip()))),
            # Token & latency costs (T0, T1)
            "t0_prompt_tokens": int(c0.get("prompt_tokens", 0)),
            "t0_completion_tokens": int(c0.get("completion_tokens", 0)),
            "t0_total_tokens": int(c0.get("total_tokens", 0)),
            "t0_latency_sec": float(c0.get("latency_sec", 0.0)),
            "t1_prompt_tokens": int(c1.get("prompt_tokens", 0)),
            "t1_completion_tokens": int(c1.get("completion_tokens", 0)),
            "t1_reasoning_tokens": int(c1.get("reasoning_tokens", 0)),
            "t1_reasoning_chars": len(reasoning_text),
            "t1_total_tokens": int(c1.get("total_tokens", 0)),
            "t1_latency_sec": float(c1.get("latency_sec", 0.0)),
            "t1_finish_reason": c1.get("finish_reason", ""),
            # 5 core zero-token static risk features + auxiliary stats
            **feats,
        }
        rows.append(row)

    df = pd.DataFrame(rows)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"\n[04_extract_risk] Saved {len(df)} rows to: {output_path}")
    if len(df) > 0:
        feature_cols = [
            "cyclomatic_complexity",
            "loc",
            "ast_max_depth",
            "external_api_calls",
            "ruff_warnings",
        ]
        print("[04_extract_risk] 5 Static Risk Features Summary (mean / median / max):")
        for col in feature_cols:
            print(
                f"  - {col:22s}: mean={df[col].mean():.2f}, "
                f"median={df[col].median():.1f}, max={df[col].max()}"
            )


if __name__ == "__main__":
    main()
