"""Robustness check: coverage collected on the *buggy* base+test_patch tree.

The gold patch uses post-fix line numbers, so here we map each hunk back to its
old-side span (all lines in the hunk, including context and removed lines) and
select tests covering any of those base lines.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import coverage

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")


def old_spans(patch_path: Path) -> tuple[dict[str, set[int]], dict[str, set[int]]]:
    """Return ({path: all old-side hunk lines}, {path: removed line numbers})."""
    spans: dict[str, set[int]] = {}
    removed: dict[str, set[int]] = {}
    current: str | None = None
    old_ln = 0
    for raw in patch_path.read_text().splitlines():
        if raw.startswith("--- a/"):
            continue
        if raw.startswith("+++ b/"):
            current = raw[6:]
            spans.setdefault(current, set())
            removed.setdefault(current, set())
        elif raw.startswith("@@"):
            m = HUNK_RE.match(raw)
            if not m:
                raise ValueError(f"bad hunk: {raw}")
            old_start = int(m.group(1))
            old_count = int(m.group(2) or 1)
            old_ln = old_start
            spans[current].update(range(old_start, old_start + old_count))
        elif current is not None:
            if raw.startswith("-") and not raw.startswith("---"):
                removed[current].add(old_ln)
                old_ln += 1
            elif raw.startswith("+") and not raw.startswith("+++"):
                pass
            elif raw.startswith(" "):
                old_ln += 1
    return spans, removed


def load(repo: Path, data_file: str) -> dict[str, dict[int, set[str]]]:
    cov = coverage.Coverage(data_file=str(repo / data_file))
    cov.load()
    data = cov.get_data()
    out: dict[str, dict[int, set[str]]] = {}
    for f in data.measured_files():
        if "/src/flask/" not in f:
            continue
        per_line: dict[int, set[str]] = {}
        for ln, contexts in data.contexts_by_lineno(f).items():
            tests = {c.split("|")[0] for c in contexts if c and "::" in c}
            if tests:
                per_line[ln] = tests
        out[f] = per_line
    return out


def main() -> None:
    repo = Path(sys.argv[1]).resolve()
    patch = Path(sys.argv[2])
    tests_file = Path(sys.argv[3])
    f2p = set(json.loads(sys.argv[4]))

    all_tests = [ln.strip() for ln in tests_file.read_text().splitlines() if "::" in ln]
    all_tests = list(dict.fromkeys(all_tests))
    by_file: dict[str, list[str]] = {}
    for t in all_tests:
        by_file.setdefault(t.split("::")[0], []).append(t)

    spans, removed = old_spans(patch)
    data_file = sys.argv[5] if len(sys.argv) > 5 else "base.coverage"
    cov = load(repo, data_file)

    def select(lines_map: dict[str, set[int]]) -> set[str]:
        sel: set[str] = set()
        for rel, lns in lines_map.items():
            per_line = cov.get(str((repo / rel).resolve()), {})
            for ln in lns:
                sel |= per_line.get(ln, set())
        return sel

    s0 = select(spans)
    s0_removed = select(removed)
    module_files = {f"tests/test_{Path(f).stem}.py" for f in spans if f.startswith("src/")}
    module_tests = {t for f in module_files for t in by_file.get(f, [])}

    def rec(sel: set[str]) -> dict:
        hit = sorted(f2p & sel)
        return {"hit": len(hit), "total": len(f2p), "missed": sorted(f2p - sel), "selected": len(sel)}

    print(
        json.dumps(
            {
                "instance": repo.name,
                "S0_hunk_span": rec(s0),
                "S0_removed_lines_only": rec(s0_removed),
                "module_file_selected": len(module_tests),
                "S0_hunk_span_missed_by_line": sorted(s0 - module_tests),
                "f2p": sorted(f2p),
                "old_spans": {k: sorted(v) for k, v in spans.items()},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
