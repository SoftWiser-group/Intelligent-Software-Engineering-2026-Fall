"""Call-Depth Weighted Ochiai SBFL (CD-Ochiai) vs. Standard Ochiai using sys.settrace.

PatchGraph v2–v4:
  Standard Ochiai ties wrapper callers and deep leaf callees when both execute on
  every failing test. CD-Ochiai tracks relative call-stack depth inside the repository
  during failing tests and weights deeper leaf execution sites higher:
      CD-Ochiai(l) = Ochiai(l) * (1.0 + alpha * norm_fail_depth(l))
"""

from __future__ import annotations

import json
import math
import subprocess

from typing import Dict, Tuple

from .worker import run_worker


_TRACE_SCRIPT = r"""
import json, os, sys, unittest

repo_dir = os.path.abspath(sys.argv[1])
sys.path.insert(0, repo_dir)

loader = unittest.TestLoader()
suite = loader.discover(repo_dir, pattern="test_*.py")

def iter_tests(s):
    for item in s:
        if isinstance(item, unittest.TestSuite):
            yield from iter_tests(item)
        else:
            yield item

records = []
for tc in iter_tests(suite):
    line_depths = {}
    def tracer(frame, event, arg):
        if event == "line":
            fn = os.path.abspath(frame.f_code.co_filename)
            if fn.startswith(repo_dir + os.sep):
                rel = os.path.relpath(fn, repo_dir)
                if not os.path.basename(rel).startswith(("test_", "holdout_")):
                    # Count repository-internal call depth
                    d = 0
                    cur = frame.f_back
                    while cur is not None:
                        cfn = os.path.abspath(cur.f_code.co_filename)
                        if cfn.startswith(repo_dir + os.sep) and not os.path.basename(cfn).startswith(("test_", "holdout_")):
                            d += 1
                        cur = cur.f_back
                    key = f"{rel}:{frame.f_lineno}"
                    if key not in line_depths or d > line_depths[key]:
                        line_depths[key] = d
        return tracer

    res = unittest.TestResult()
    sys.settrace(tracer)
    try:
        tc.run(res)
    finally:
        sys.settrace(None)

    records.append({
        "test_id": tc.id(),
        "passed": res.wasSuccessful(),
        "line_depths": line_depths,
    })

print(json.dumps(records))
"""


def compute_sbfl_spectra(
    repo_dir: str,
    use_call_depth: bool = True,
    alpha: float = 0.45,
    timeout: int = 10,
) -> Dict[Tuple[str, int], float]:
    """Return per-(file, line) suspiciousness using Standard Ochiai or CD-Ochiai."""
    try:
        proc = run_worker(repo_dir, _TRACE_SCRIPT, [repo_dir], timeout)
    except subprocess.TimeoutExpired:
        return {}

    if proc.returncode != 0 or not proc.stdout.strip():
        return {}

    try:
        records = json.loads(proc.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        return {}

    total_fail = sum(1 for r in records if not r["passed"])
    if total_fail == 0:
        return {}

    ef: Dict[Tuple[str, int], int] = {}
    ep: Dict[Tuple[str, int], int] = {}
    fail_depth_sum: Dict[Tuple[str, int], int] = {}

    for rec in records:
        for key_str, depth in rec["line_depths"].items():
            rel, ln_s = key_str.rsplit(":", 1)
            loc = (rel, int(ln_s))
            if rec["passed"]:
                ep[loc] = ep.get(loc, 0) + 1
            else:
                ef[loc] = ef.get(loc, 0) + 1
                fail_depth_sum[loc] = fail_depth_sum.get(loc, 0) + int(depth)

    max_avg_depth = 1.0
    avg_depths: Dict[Tuple[str, int], float] = {}
    for loc, f_cov in ef.items():
        ad = fail_depth_sum.get(loc, 0) / max(f_cov, 1)
        avg_depths[loc] = ad
        if ad > max_avg_depth:
            max_avg_depth = ad

    scores: Dict[Tuple[str, int], float] = {}
    for loc in set(ef.keys()) | set(ep.keys()):
        f_cov = ef.get(loc, 0)
        p_cov = ep.get(loc, 0)
        if f_cov == 0:
            scores[loc] = 0.0
            continue
        ochiai = f_cov / math.sqrt(total_fail * (f_cov + p_cov))
        if use_call_depth:
            norm_d = avg_depths.get(loc, 0.0) / max_avg_depth
            scores[loc] = ochiai * (1.0 + alpha * norm_d)
        else:
            scores[loc] = ochiai

    # Normalize to [0, 1]
    max_sc = max(scores.values(), default=1.0) or 1.0
    return {loc: round(sc / max_sc, 4) for loc, sc in scores.items()}
