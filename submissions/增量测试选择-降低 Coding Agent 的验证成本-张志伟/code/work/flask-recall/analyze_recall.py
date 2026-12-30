"""Offline line-level test-selection recall analysis.

For a SWE-bench instance:
  1. parse the gold patch to get added line numbers in the post-fix files,
  2. read coverage contexts (pytest-cov --cov-context=test) to map test -> covered lines,
  3. select tests whose coverage intersects the added lines (S0), plus a
     same-module safety net, and compare with the naive file-name heuristic,
  4. report FAIL_TO_PASS recall and selected counts.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import coverage

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def added_lines(patch_path: Path) -> dict[str, set[int]]:
    """Return {new_path: {added line numbers}} for the gold diff."""
    added: dict[str, set[int]] = {}
    current: str | None = None
    new_ln = 0
    for raw in patch_path.read_text().splitlines():
        if raw.startswith("+++ b/"):
            current = raw[6:]
            added.setdefault(current, set())
        elif raw.startswith("@@"):
            m = HUNK_RE.match(raw)
            if not m:
                raise ValueError(f"bad hunk: {raw}")
            new_ln = int(m.group(1))
        elif current is not None:
            if raw.startswith("+") and not raw.startswith("+++"):
                added[current].add(new_ln)
                new_ln += 1
            elif raw.startswith("-") and not raw.startswith("---"):
                pass
            elif raw.startswith(" "):
                new_ln += 1
            # "\ No newline at end of file" -> no advance
    return added


def is_code(line: str) -> bool:
    s = line.strip()
    return bool(s) and not s.startswith("#")


def covered_by_line(repo: Path) -> tuple[dict[str, dict[int, set[str]]], set[str]]:
    """Return ({abs_file: {line: {test ids}}}, all test ids seen in contexts)."""
    cov = coverage.Coverage(data_file=str(repo / ".coverage"))
    cov.load()
    data = cov.get_data()
    mapping: dict[str, dict[int, set[str]]] = {}
    seen: set[str] = set()
    for f in data.measured_files():
        if "/src/flask/" not in f:
            continue
        per_line: dict[int, set[str]] = {}
        for ln, contexts in data.contexts_by_lineno(f).items():
            tests = {c.split("|")[0] for c in contexts if c and "::" in c}
            if tests:
                per_line[ln] = tests
                seen |= tests
        mapping[f] = per_line
    return mapping, seen


def main() -> None:
    repo = Path(sys.argv[1]).resolve()
    patch = Path(sys.argv[2])
    tests_file = Path(sys.argv[3])
    f2p = set(json.loads(sys.argv[4]))
    label = sys.argv[5]

    all_tests = [ln.strip() for ln in tests_file.read_text().splitlines() if "::" in ln]
    all_tests = list(dict.fromkeys(all_tests))
    by_file: dict[str, list[str]] = {}
    for t in all_tests:
        by_file.setdefault(t.split("::")[0], []).append(t)

    added = added_lines(patch)
    src_added = {f: ls for f, ls in added.items() if f.startswith("src/")}
    changed_modules = {Path(f).stem for f in src_added}
    module_test_files = {f"tests/test_{m}.py" for m in changed_modules}

    cov_map, seen = covered_by_line(repo)

    # restrict added lines to code lines (drop blank / comment-only additions)
    code_added: dict[str, set[int]] = {}
    for rel, lns in src_added.items():
        text = (repo / rel).read_text().splitlines()
        code_added[rel] = {ln for ln in lns if ln <= len(text) and is_code(text[ln - 1])}

    s0: set[str] = set()
    s0_raw: set[str] = set()
    hits: dict[str, list[str]] = {}
    for rel, lns in src_added.items():
        absf = str((repo / rel).resolve())
        per_line = cov_map.get(absf, {})
        for ln in lns:
            tests = per_line.get(ln, set())
            s0_raw |= tests
        for ln in code_added.get(rel, set()):
            tests = per_line.get(ln, set())
            if tests:
                hits[f"{rel}:{ln}"] = sorted(tests)
            s0 |= tests

    module_tests = {t for f in module_test_files for t in by_file.get(f, [])}
    s0_module = s0 | module_tests

    def recall(sel: set[str]) -> tuple[int, int, list[str]]:
        hit = sorted(f2p & sel)
        return len(hit), len(f2p), sorted(f2p - sel)

    report = {
        "instance": label,
        "total_collected": len(all_tests),
        "tests_with_coverage_context": len(seen),
        "changed_files": sorted(src_added),
        "added_line_count_raw": sum(len(v) for v in src_added.values()),
        "added_code_line_count": sum(len(v) for v in code_added.values()),
        "added_code_lines": {k: sorted(v) for k, v in code_added.items()},
        "naive_test_files": sorted(module_test_files),
        "naive_selected": len(module_tests),
        "naive_recall": {
            "hit": recall(module_tests)[0],
            "total": recall(module_tests)[1],
            "missed": recall(module_tests)[2],
        },
        "S0_raw_selected": len(s0_raw),
        "S0_selected": len(s0),
        "S0_recall": {
            "hit": recall(s0)[0],
            "total": recall(s0)[1],
            "missed": recall(s0)[2],
        },
        "S0_plus_module_selected": len(s0_module),
        "S0_plus_module_recall": {
            "hit": recall(s0_module)[0],
            "total": recall(s0_module)[1],
            "missed": recall(s0_module)[2],
        },
        "f2p": sorted(f2p),
        "f2p_line_hits": {k: v for k, v in hits.items() if set(v) & f2p},
        "s0_extra_over_module": sorted(s0 - module_tests),
        "module_not_in_s0": sorted(module_tests - s0),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
