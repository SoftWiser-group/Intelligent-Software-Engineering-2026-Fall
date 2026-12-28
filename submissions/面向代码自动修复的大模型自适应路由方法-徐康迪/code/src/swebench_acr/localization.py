"""Leak-free Hybrid Fault Localization, Verbatim Multi-File Context Slicer, and Issue Reproducer."""

from __future__ import annotations

import ast
import json
import math
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.swebench_acr.harness import (
    ensure_worktree_at_commit,
    run_repo_test_files,
    run_reproduction_script,
)

_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
_CAMEL_RE = re.compile(r"\b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+\b")
_DOTTED_RE = re.compile(r"\b[a-zA-Z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)+\b")
_PATH_MENTION_RE = re.compile(r"\b[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+\.py\b")

_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "when", "should", "would",
    "could", "have", "has", "does", "not", "are", "was", "were", "will", "but", "can",
    "into", "only", "also", "more", "some", "than", "then", "them", "they", "what",
    "which", "where", "while", "after", "before", "about", "using", "used", "use",
    "python", "none", "true", "false", "self", "return", "def", "class", "import",
    "error", "issue", "bug", "test", "tests", "file", "line", "code", "example",
}


def _is_test_path(rel_path: str) -> bool:
    p = rel_path.replace("\\", "/").lower()
    parts = p.split("/")
    fname = parts[-1]
    return (
        "tests" in parts
        or "testing" in parts
        or fname.startswith("test_")
        or fname.endswith("_test.py")
        or fname == "conftest.py"
        or fname == "runtests.py"
    )


def list_repo_python_files(wt_dir: Path) -> tuple[list[str], list[str]]:
    """Return `(source_py_files, test_py_files)` tracked at current commit."""
    proc = subprocess.run(
        ["git", "ls-files", "*.py"],
        cwd=str(wt_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=True,
    )
    src_files: list[str] = []
    tst_files: list[str] = []
    for raw in proc.stdout.splitlines():
        p = raw.strip().replace("\\", "/")
        if not p or "/migrations/" in p or p.startswith("docs/") or p.startswith("benchmarks/"):
            continue
        if _is_test_path(p):
            fname = p.rsplit("/", 1)[-1].lower()
            # Only keep actual runnable test modules (e.g., `tests.py`, `test_*.py`, `*_test.py`)
            if fname == "tests.py" or fname.startswith("test_") or fname.endswith("_test.py") or fname.endswith("_tests.py"):
                tst_files.append(p)
        else:
            src_files.append(p)
    return src_files, tst_files


def extract_issue_signals(problem_statement: str) -> dict[str, Any]:
    text = problem_statement or ""
    paths = list(dict.fromkeys(m.replace("\\", "/") for m in _PATH_MENTION_RE.findall(text)))
    camels = list(dict.fromkeys(_CAMEL_RE.findall(text)))
    dotteds = list(dict.fromkeys(_DOTTED_RE.findall(text)))

    raw_tokens = [t for t in _TOKEN_RE.findall(text) if t.lower() not in _STOPWORDS]
    # Split camelCase and snake_case tokens too
    expanded: list[str] = []
    for tok in raw_tokens:
        expanded.append(tok.lower())
        for sub in tok.split("_"):
            if len(sub) >= 3 and sub.lower() not in _STOPWORDS:
                expanded.append(sub.lower())

    # Convert dotted paths like `django.db.models.query.QuerySet` into candidate path substrings
    dotted_path_hints: list[str] = []
    for d in dotteds:
        segs = d.split(".")
        for end_i in range(len(segs), 1, -1):
            cand = "/".join(segs[:end_i]) + ".py"
            dotted_path_hints.append(cand.lower())

    return {
        "paths": paths,
        "camels": camels,
        "dotteds": dotteds,
        "dotted_path_hints": list(dict.fromkeys(dotted_path_hints)),
        "query_counts": Counter(expanded),
    }


def rank_repo_files_lexical(
    wt_dir: Path,
    problem_statement: str,
    top_k_src: int = 22,
    top_k_test: int = 10,
) -> tuple[list[str], list[str]]:
    """Fast two-stage BM25 + path/symbol boost ranking over tracked `.py` files (zero leakage)."""
    src_files, tst_files = list_repo_python_files(wt_dir)
    sig = extract_issue_signals(problem_statement)
    q_counts: Counter[str] = sig["query_counts"]
    q_terms = [t for t, _ in q_counts.most_common(45)]
    explicit_paths_low = [p.lower() for p in sig["paths"]]
    dotted_hints_low: list[str] = sig["dotted_path_hints"]
    high_value_symbols = set(sig["camels"]) | {
        d.split(".")[-1] for d in sig["dotteds"] if len(d.split(".")[-1]) >= 4
    }

    def _path_prior(rel_p: str) -> float:
        pl = rel_p.lower()
        score = 0.0
        for ep in explicit_paths_low:
            if pl == ep or pl.endswith("/" + ep):
                score += 45.0
            elif ep in pl:
                score += 25.0
        for dh in dotted_hints_low:
            if pl.endswith(dh):
                score += 30.0
        p_tokens = set(re.findall(r"[a-z0-9]+", pl))
        for qt in q_terms[:25]:
            if qt in p_tokens:
                score += 3.0
        return score

    # Pre-filter up to 450 source files & 250 test files if repo has thousands of files (like Django/SymPy)
    if len(src_files) > 450:
        src_scored_path = sorted(src_files, key=lambda p: (-_path_prior(p), p))
        src_pool = src_scored_path[:450]
    else:
        src_pool = src_files

    def _bm25_rank(pool: list[str], top_k: int) -> list[str]:
        if not pool:
            return []
        doc_tfs: list[Counter[str]] = []
        doc_lens: list[int] = []
        sym_hits: list[int] = []
        df: Counter[str] = Counter()

        q_set = set(q_terms)
        for rel_p in pool:
            try:
                txt = (wt_dir / rel_p).read_text(encoding="utf-8", errors="replace")
            except Exception:
                txt = ""
            s_hit = sum(1 for sym in high_value_symbols if sym in txt)
            sym_hits.append(s_hit)
            toks = [t.lower() for t in _TOKEN_RE.findall(txt[:60000])]
            doc_lens.append(max(1, len(toks)))
            tf = Counter(t for t in toks if t in q_set)
            doc_tfs.append(tf)
            for t in tf:
                df[t] += 1

        n_docs = len(pool)
        avgdl = sum(doc_lens) / max(1, n_docs)
        k1, b = 1.5, 0.75

        scored: list[tuple[float, str]] = []
        for idx, rel_p in enumerate(pool):
            s = _path_prior(rel_p) + 4.5 * sym_hits[idx]
            tf = doc_tfs[idx]
            dl = doc_lens[idx]
            for term in q_terms:
                f = tf.get(term, 0)
                if f <= 0:
                    continue
                n_q = df.get(term, 0)
                idf = math.log(1.0 + (n_docs - n_q + 0.5) / (n_q + 0.5))
                denom = f + k1 * (1.0 - b + b * dl / max(1.0, avgdl))
                s += idf * (f * (k1 + 1.0)) / denom
            scored.append((s, rel_p))

        scored.sort(key=lambda x: (-x[0], x[1]))
        return [p for _, p in scored[:top_k]]

    ranked_src = _bm25_rank(src_pool, top_k=top_k_src)

    # Boost test files matching stem names of top ranked source files
    top_stems = {Path(p).stem.lower() for p in ranked_src[:8] if Path(p).stem != "__init__"}

    def _test_prior(tp: str) -> float:
        s = _path_prior(tp)
        tl = tp.lower()
        for st in top_stems:
            if f"test_{st}" in tl or f"/{st}/" in tl or tl.endswith(f"/{st}.py"):
                s += 18.0
        return s

    tst_pool = sorted(tst_files, key=lambda p: (-_test_prior(p), p))[:220]
    ranked_tst = _bm25_rank(tst_pool, top_k=top_k_test)
    rank_pos = {p: idx for idx, p in enumerate(ranked_tst)}
    ranked_tst = sorted(ranked_tst, key=lambda p: (-_test_prior(p) - (10.0 - rank_pos[p]), p))
    return ranked_src, ranked_tst[:top_k_test]


def summarize_file_ast_outline(file_path: Path, max_items: int = 35) -> str:
    """Build compact class/function signature outline with line numbers for localization prompt."""
    try:
        src = file_path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src)
    except Exception:
        return "(could not parse AST)"

    items: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods = [
                f"{m.name}(L{m.lineno})"
                for m in node.body
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            m_str = ", ".join(methods[:12]) + ("..." if len(methods) > 12 else "")
            items.append(f"  class {node.name} (L{node.lineno}-L{getattr(node, 'end_lineno', node.lineno)}): [{m_str}]")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            items.append(f"  def {node.name} (L{node.lineno}-L{getattr(node, 'end_lineno', node.lineno)})")
        if len(items) >= max_items:
            items.append("  ...")
            break
    return "\n".join(items) if items else "  (module-level definitions)"


def build_verbatim_file_context(
    wt_dir: Path,
    selected_files: list[str],
    target_symbols: list[str],
    problem_statement: str,
    max_lines_per_file: int = 240,
    max_total_chars: int = 44000,
) -> str:
    """Extract 100% verbatim Python code slices (no line-number prefixes inside code fences!)."""
    sig = extract_issue_signals(problem_statement)
    keywords = set(target_symbols) | set(sig["camels"]) | {
        t for t, _ in sig["query_counts"].most_common(20) if len(t) >= 4
    }

    sections: list[str] = []
    used_chars = 0

    for rel_p in selected_files:
        fpath = wt_dir / rel_p
        if not fpath.exists() or not fpath.is_file():
            continue
        raw_text = fpath.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        lines = raw_text.split("\n")
        n_lines = len(lines)

        if n_lines <= max_lines_per_file:
            block = (
                f"### FILE: {rel_p} (full file, lines 1-{n_lines})\n"
                f"```python\n{raw_text}\n```"
            )
        else:
            # Locate AST nodes (classes/methods/functions) matching target_symbols or issue keywords
            spans: list[tuple[int, int]] = [(1, min(n_lines, 35))]  # Always include top imports!
            try:
                tree = ast.parse(raw_text)
                scored_nodes: list[tuple[int, int, int]] = []
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        start_l = int(node.lineno)
                        end_l = int(getattr(node, "end_lineno", start_l + 25))
                        length = end_l - start_l + 1
                        # Prefer methods/functions over gigantic 1000-line classes
                        if isinstance(node, ast.ClassDef) and length > 140:
                            # Include class header + docstring/attrs
                            cls_seg = "\n".join(lines[start_l - 1 : min(n_lines, start_l + 18)])
                            sc = (6 if node.name in target_symbols else 0) + sum(
                                1 for kw in keywords if kw.lower() in cls_seg.lower()
                            )
                            if sc > 0:
                                spans.append((max(1, start_l - 2), min(n_lines, start_l + 18)))
                            continue
                        seg_txt = "\n".join(lines[start_l - 1 : end_l])
                        sc = 0
                        if node.name in target_symbols:
                            sc += 12
                        for kw in keywords:
                            if kw.lower() == node.name.lower():
                                sc += 8
                            elif kw.lower() in seg_txt.lower():
                                sc += 2
                        if sc > 0:
                            scored_nodes.append((sc, start_l, min(end_l, start_l + 120)))

                scored_nodes.sort(key=lambda x: (-x[0], x[1]))
                budget_lines = max_lines_per_file - 35
                for _, s_l, e_l in scored_nodes:
                    if budget_lines <= 0:
                        break
                    lo = max(1, s_l - 4)
                    hi = min(n_lines, e_l + 4)
                    spans.append((lo, hi))
                    budget_lines -= (hi - lo + 1)
            except Exception:
                # Line-keyword fallback if AST failed
                for i, ln in enumerate(lines, start=1):
                    if any(kw.lower() in ln.lower() for kw in list(keywords)[:10]):
                        spans.append((max(1, i - 15), min(n_lines, i + 25)))
                        if len(spans) >= 6:
                            break

            # Merge overlapping spans
            spans.sort()
            merged: list[tuple[int, int]] = []
            for lo, hi in spans:
                if merged and lo <= merged[-1][1] + 5:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
                else:
                    merged.append((lo, hi))

            slice_parts: list[str] = []
            for lo, hi in merged:
                snippet = "\n".join(lines[lo - 1 : hi])
                slice_parts.append(f"# --- {rel_p}: verbatim lines {lo}-{hi} of {n_lines} ---\n```python\n{snippet}\n```")
            block = f"### FILE: {rel_p} (selected verbatim excerpts from {n_lines} lines)\n" + "\n\n".join(slice_parts)

        if used_chars + len(block) > max_total_chars and sections:
            break
        sections.append(block)
        used_chars += len(block)

    return "\n\n".join(sections)


@dataclass
class LocalizationBundle:
    instance_id: str
    repo: str
    selected_source_files: list[str]
    target_symbols: list[str]
    existing_test_files: list[str]
    baseline_passed_test_ids: list[str]
    repro_code: str
    repro_valid: bool
    repro_initial_output: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    latency_sec: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "repo": self.repo,
            "selected_source_files": self.selected_source_files,
            "target_symbols": self.target_symbols,
            "existing_test_files": self.existing_test_files,
            "baseline_passed_test_ids": self.baseline_passed_test_ids,
            "repro_code": self.repro_code,
            "repro_valid": self.repro_valid,
            "repro_initial_output": self.repro_initial_output,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "cost_usd": self.cost_usd,
            "latency_sec": self.latency_sec,
        }


def _build_localization_and_repro_prompt(
    repo: str,
    problem_statement: str,
    ranked_src: list[str],
    ranked_tst: list[str],
    wt_dir: Path,
) -> list[dict[str, str]]:
    outlines: list[str] = []
    for idx, rel_p in enumerate(ranked_src[:18], start=1):
        outline = summarize_file_ast_outline(wt_dir / rel_p, max_items=22)
        outlines.append(f"{idx}. `{rel_p}`\n{outline}")

    django_hint = ""
    if repo == "django/django":
        django_hint = (
            "\nCRITICAL RULES for `django/django` standalone reproduction scripts:\n"
            "  1. Configure minimal settings and call `django.setup()` before importing models/forms/templates:\n"
            "     import django\n"
            "     from django.conf import settings\n"
            "     if not settings.configured:\n"
            "         settings.configure(\n"
            "             INSTALLED_APPS=['django.contrib.contenttypes', 'django.contrib.auth'],\n"
            "             DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}},\n"
            "             TEMPLATES=[{'BACKEND': 'django.template.backends.django.DjangoTemplates'}],\n"
            "             SECRET_KEY='t',\n"
            "         )\n"
            "     django.setup()\n"
            "  2. Every custom `models.Model` subclass defined in your script MUST include:\n"
            "     `class Meta: app_label = 'contenttypes'`\n"
            "     AND create its SQLite table via:\n"
            "     `from django.db import connection`\n"
            "     `with connection.schema_editor() as editor: editor.create_model(YourModel)`\n"
            "  3. NEVER catch the bug exception and exit 0! Let `assert` fail or call `sys.exit(1)` when the bug occurs.\n"
        )

    sys_prompt = (
        "You are an expert Python software engineer performing fault localization and minimal bug reproduction.\n"
        "Given a GitHub issue and candidate repository files, output:\n"
        "1. A JSON metadata block enclosed in ```json ... ``` with keys:\n"
        '   - "source_files": list of up to 4 repository source file paths most likely needing inspection/edits;\n'
        '   - "target_symbols": list of up to 8 class or function/method names involved;\n'
        '   - "existing_test_files": list of 1 to 2 existing test file paths from the candidate test list for regression checks.\n'
        "2. Immediately after, a standalone Python reproduction script enclosed in ```python ... ``` that:\n"
        "   - Runs directly under `python reproduce.py` with the repository on PYTHONPATH;\n"
        "   - Triggers the exact bug described in the issue so it FAILS (non-zero exit / AssertionError / buggy exception) on the unpatched repo, and EXITS 0 once fixed."
        + django_hint
    )

    user_prompt = (
        f"### Repository: `{repo}`\n\n"
        f"### Issue Description\n{problem_statement.strip()[:5500]}\n\n"
        f"### Candidate Source Files (with AST outlines)\n" + "\n".join(outlines) + "\n\n"
        f"### Candidate Existing Test Files\n" + "\n".join(f"- `{tp}`" for tp in ranked_tst[:10])
    )
    return [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _parse_loc_response(
    raw_resp: str,
    ranked_src: list[str],
    ranked_tst: list[str],
    wt_dir: Path,
) -> tuple[list[str], list[str], list[str], str]:
    src_files: list[str] = []
    symbols: list[str] = []
    tst_files: list[str] = []

    json_blocks = re.findall(r"```json\s*(.*?)```", raw_resp or "", flags=re.DOTALL | re.IGNORECASE)
    for jb in json_blocks:
        try:
            obj = json.loads(jb.strip())
            if isinstance(obj, dict):
                for fp in obj.get("source_files", []) or []:
                    norm = str(fp).strip().strip("`").replace("\\", "/")
                    if (wt_dir / norm).is_file() and not _is_test_path(norm) and norm not in src_files:
                        src_files.append(norm)
                for sym in obj.get("target_symbols", []) or []:
                    s = str(sym).strip().split(".")[-1]
                    if s and s not in symbols:
                        symbols.append(s)
                for tp in obj.get("existing_test_files", []) or []:
                    norm_t = str(tp).strip().strip("`").replace("\\", "/")
                    if (wt_dir / norm_t).is_file() and norm_t not in tst_files:
                        tst_files.append(norm_t)
                break
        except Exception:
            continue

    # Top-up / fallback from lexical ranking so we always have up to 5 source files & 1-2 test files
    for p in ranked_src:
        if len(src_files) >= 4:
            break
        if p not in src_files and (wt_dir / p).is_file():
            src_files.append(p)

    # Zero-leakage AST/regex symbol-definition expansion: if LLM named a target class/function
    # (e.g., `UpdateQuery` or `SQLUpdateCompiler`) defined in another repo source file, include that file!
    if symbols:
        all_src, _ = list_repo_python_files(wt_dir)
        sym_patterns = [
            re.compile(rf"^\s*(?:class|def)\s+{re.escape(sym)}\b", re.MULTILINE)
            for sym in symbols[:8]
            if len(sym) >= 4 and sym not in {"__init__", "__str__", "__repr__", "test"}
        ]
        if sym_patterns:
            # Search ranked_src first, then remaining source files in same top-level packages
            pkg_prefixes = tuple({p.rsplit("/", 1)[0] + "/" for p in src_files if "/" in p})
            search_order = list(ranked_src) + [
                p for p in all_src if p not in ranked_src and (not pkg_prefixes or p.startswith(pkg_prefixes))
            ]
            for cand_p in search_order[:350]:
                if len(src_files) >= 6:
                    break
                if cand_p in src_files:
                    continue
                try:
                    txt = (wt_dir / cand_p).read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                if any(rx.search(txt) for rx in sym_patterns):
                    src_files.append(cand_p)

    for p in ranked_src:
        if len(src_files) >= 5:
            break
        if p not in src_files and (wt_dir / p).is_file():
            src_files.append(p)

    for tp in ranked_tst:
        if len(tst_files) >= 2:
            break
        if tp not in tst_files and (wt_dir / tp).is_file():
            tst_files.append(tp)

    py_blocks = re.findall(r"```(?:python|py)\s*\n(.*?)```", raw_resp or "", flags=re.DOTALL | re.IGNORECASE)
    repro_code = py_blocks[-1].strip() if py_blocks else ""
    return src_files[:6], symbols[:12], tst_files[:2], repro_code


def localize_and_build_repro(
    task_row: dict[str, Any],
    llm_caller: Any,
    weak_model_alias: str = "qwen",
    worker_tag: str = "loc0",
) -> LocalizationBundle:
    """Run leak-free localization + standalone reproducer validation + baseline existing test snapshot."""
    iid = str(task_row["instance_id"])
    repo = str(task_row["repo"])
    base_commit = str(task_row["base_commit"])
    problem = str(task_row["problem_statement"])

    wt_dir = ensure_worktree_at_commit(repo, base_commit, worker_tag=worker_tag)
    ranked_src, ranked_tst = rank_repo_files_lexical(wt_dir, problem, top_k_src=20, top_k_test=10)

    msgs = _build_localization_and_repro_prompt(repo, problem, ranked_src, ranked_tst, wt_dir)
    res1 = llm_caller(weak_model_alias, msgs, max_tokens=3500)

    ptok = res1["prompt_tokens"]
    ctok = res1["completion_tokens"]
    cost = res1["cost_usd"]
    lat = res1["latency_sec"]

    src_files, symbols, tst_files, repro_code = _parse_loc_response(
        res1["raw_response"], ranked_src, ranked_tst, wt_dir
    )

    # Validate reproduction script on unpatched base_commit
    _SCRIPT_BUG_MARKERS = (
        "SyntaxError:",
        "IndentationError:",
        "ImproperlyConfigured:",
        "AppRegistryNotReady:",
        "doesn't declare an explicit app_label",
        "OperationalError: no such table:",
        "ModuleNotFoundError: No module named 'reproduce",
        "ModuleNotFoundError: No module named '__main__",
    )
    repro_valid = False
    repro_out = ""
    if repro_code:
        rc, out, to, _ = run_reproduction_script(wt_dir, repro_code, timeout=25.0)
        repro_out = out[-1000:]
        is_script_bug = any(err_kw in out for err_kw in _SCRIPT_BUG_MARKERS)
        if (not to) and rc != 0 and (not is_script_bug):
            repro_valid = True
        else:
            # 1 refinement pass if repro script exited 0 (didn't trigger bug) or had setup/syntax/app_label error
            why = (
                f"Your script exited with code 0 on the UNPATCHED repository (output: {repro_out[-400:]}). "
                "Do NOT catch exceptions and exit 0 — raise `AssertionError` or `sys.exit(1)` when the bug manifests!"
                if rc == 0
                else f"Your script failed due to a script/Django-setup error or timeout (rc={rc}, timed_out={to}):\n{repro_out}\n"
                     "Remember: any Django `models.Model` in `__main__` MUST declare `class Meta: app_label = 'contenttypes'` "
                     "and create its table via `with connection.schema_editor() as ed: ed.create_model(MyModel)`!"
            )
            fix_msgs = [
                msgs[0],
                msgs[1],
                {"role": "assistant", "content": res1["raw_response"]},
                {
                    "role": "user",
                    "content": (
                        f"{why}\nRewrite ONLY the standalone ```python ... ``` reproduction script so that it "
                        f"cleanly triggers the actual reported bug and exits non-zero on the unpatched commit."
                    ),
                },
            ]
            res2 = llm_caller(weak_model_alias, fix_msgs, max_tokens=1600)
            ptok += res2["prompt_tokens"]
            ctok += res2["completion_tokens"]
            cost += res2["cost_usd"]
            lat += res2["latency_sec"]
            py_b2 = re.findall(r"```(?:python|py)\s*\n(.*?)```", res2["raw_response"] or "", flags=re.DOTALL | re.IGNORECASE)
            if py_b2:
                repro_code2 = py_b2[-1].strip()
                rc2, out2, to2, _ = run_reproduction_script(wt_dir, repro_code2, timeout=25.0)
                is_script_bug2 = any(k in out2 for k in _SCRIPT_BUG_MARKERS)
                if (not to2) and rc2 != 0 and (not is_script_bug2):
                    repro_code = repro_code2
                    repro_out = out2[-1000:]
                    repro_valid = True

    # Snapshot baseline passing tests in localized existing test files (cap fast execution)
    valid_tst_files: list[str] = []
    baseline_passed: set[str] = set()
    for tf in tst_files[:2]:
        _, _, to_t, sec_t, p_ids, _ = run_repo_test_files(repo, wt_dir, [tf], timeout=45.0)
        if (not to_t) and len(p_ids) > 0 and sec_t <= 35.0:
            valid_tst_files.append(tf)
            baseline_passed.update(p_ids)
            if len(baseline_passed) >= 40:
                break

    return LocalizationBundle(
        instance_id=iid,
        repo=repo,
        selected_source_files=src_files,
        target_symbols=symbols,
        existing_test_files=valid_tst_files,
        baseline_passed_test_ids=sorted(baseline_passed),
        repro_code=repro_code if repro_valid else "",
        repro_valid=repro_valid,
        repro_initial_output=repro_out,
        prompt_tokens=ptok,
        completion_tokens=ctok,
        cost_usd=round(cost, 8),
        latency_sec=round(lat, 4),
    )
