"""HardSWE-Bench-40: 40 multi-file Python repository bugs across 4 hard SE dimensions.

Dimensions:
  1. CallChain (12 tasks, HSB-01..HSB-12): 4-5 files/repo, 3-hop call chains where Issue
     text points to shallow API wrappers and standard Ochiai ties caller & callee.
  2. OverfitTrap (12 tasks, HSB-13..HSB-24): Sparse public tests (1-2 cases) where greedy
     constant/!= patches pass public tests but fail hidden Holdout tests.
  3. MultiHunk (8 tasks, HSB-25..HSB-32): Compound 2-fault bugs across 2 files/functions
     requiring progressive multi-hunk state carryover across iterations.
  4. StandardMultiFile (8 tasks, HSB-33..HSB-40): Classic 4-file repo bugs (guards,
     pagination, exception handling, defensive copies, clamping).
"""

from __future__ import annotations

from typing import Any, Dict, List


_DISTRACTORS = {
    "telemetry.py": (
        "def record_metric(name, val):\n"
        "    return {'metric': name, 'value': val}\n\n"
        "def format_event(tag, payload):\n"
        "    return f'[{tag}] {payload}'\n"
    ),
    "validators.py": (
        "def is_non_empty(items):\n"
        "    return bool(items)\n\n"
        "def clamp_int(val, lo, hi):\n"
        "    return max(lo, min(hi, val))\n"
    ),
}


def _make_callchain_task(
    tid: str,
    domain_kw: str,
    issue_title: str,
    issue_body: str,
    api_fn: str,
    svc_fn: str,
    leaf_fn: str,
    leaf_code: str,
    pub_tests: str,
    holdout_tests: str,
) -> Dict[str, Any]:
    """Build a 5-file 3-hop call-chain repository (api -> service -> engine + 2 distractors)."""
    files = dict(_DISTRACTORS)
    files["api.py"] = (
        f"from service import {svc_fn}\n\n"
        f"def {api_fn}(*args):\n"
        f"    '''Public {domain_kw} API endpoint handler for {issue_title.lower()}.'''\n"
        f"    return {svc_fn}(*args)\n\n"
        f"def health_check_{domain_kw}():\n"
        f"    return 'ok'\n"
    )
    files["service.py"] = (
        f"from engine import {leaf_fn}\n\n"
        f"def {svc_fn}(*args):\n"
        f"    '''Core {domain_kw} service orchestrator handling {issue_title.lower()}.'''\n"
        f"    return {leaf_fn}(*args)\n\n"
        f"def describe_{domain_kw}():\n"
        f"    return '{domain_kw}'\n"
    )
    files["engine.py"] = leaf_code
    files["test_public.py"] = pub_tests
    return {
        "task_id": tid,
        "dimension": "CallChain",
        "issue_title": issue_title,
        "issue_body": issue_body,
        "ground_truth_files": ["engine.py"],
        "ground_truth_funcs": [leaf_fn],
        "files": files,
        "holdout_tests": holdout_tests,
    }


def _make_overfit_task(
    tid: str,
    issue_title: str,
    issue_body: str,
    func_name: str,
    core_code: str,
    pub_tests: str,
    holdout_tests: str,
) -> Dict[str, Any]:
    """Build a 4-file repo with sparse public tests that trigger plausible-but-overfitted patches."""
    files = dict(_DISTRACTORS)
    files["helpers.py"] = "def noop_flag(x):\n    return bool(x)\n"
    files["core.py"] = core_code
    files["test_public.py"] = pub_tests
    return {
        "task_id": tid,
        "dimension": "OverfitTrap",
        "issue_title": issue_title,
        "issue_body": issue_body,
        "ground_truth_files": ["core.py"],
        "ground_truth_funcs": [func_name],
        "files": files,
        "holdout_tests": holdout_tests,
    }


def _make_multihunk_task(
    tid: str,
    issue_title: str,
    issue_body: str,
    mod_a_code: str,
    mod_b_code: str,
    fn_a: str,
    fn_b: str,
    pub_tests: str,
    holdout_tests: str,
) -> Dict[str, Any]:
    """Build a 4-file repo with 2 independent bugs across mod_a.py and mod_b.py."""
    files = dict(_DISTRACTORS)
    files["mod_a.py"] = mod_a_code
    files["mod_b.py"] = mod_b_code
    files["test_public.py"] = pub_tests
    return {
        "task_id": tid,
        "dimension": "MultiHunk",
        "issue_title": issue_title,
        "issue_body": issue_body,
        "ground_truth_files": ["mod_a.py", "mod_b.py"],
        "ground_truth_funcs": [fn_a, fn_b],
        "files": files,
        "holdout_tests": holdout_tests,
    }


def get_hardswe40_tasks() -> List[Dict[str, Any]]:
    tasks: List[Dict[str, Any]] = []

    # =========================================================================
    # DIMENSION 1: 12 CallChain Tasks (HSB-01 .. HSB-12)
    # 5 files/repo, 3-hop call chain: api.py -> service.py -> engine.py
    # =========================================================================
    callchain_specs = [
        (
            "HSB-01", "routing", "Route gateway rejects exact hop limit",
            "Public routing gateway API fails when hop count equals allowed budget.",
            "handle_route", "dispatch_route", "eval_hop",
            "def eval_hop(used, cap):\n    return used < cap\n",
            "import unittest\nfrom api import handle_route\nclass T(unittest.TestCase):\n"
            "    def test_eq(self): self.assertTrue(handle_route(5, 5))\n"
            "    def test_ok(self): self.assertTrue(handle_route(2, 5))\n"
            "    def test_over(self): self.assertFalse(handle_route(6, 5))\n",
            "import unittest\nfrom api import handle_route\nclass H(unittest.TestCase):\n"
            "    def test_zero(self): self.assertTrue(handle_route(0, 0))\n"
            "    def test_gt(self): self.assertFalse(handle_route(9, 8))\n",
        ),
        (
            "HSB-02", "ranking", "Leaderboard API sorts top scores backwards",
            "Ranking gateway returns lowest scores instead of descending order.",
            "fetch_board", "build_board", "sort_slice",
            "def sort_slice(vals, k):\n    return sorted(vals, reverse=False)[:k]\n",
            "import unittest\nfrom api import fetch_board\nclass T(unittest.TestCase):\n"
            "    def test_top(self): self.assertEqual(fetch_board([10, 80, 30], 2), [80, 30])\n",
            "import unittest\nfrom api import fetch_board\nclass H(unittest.TestCase):\n"
            "    def test_ties(self): self.assertEqual(fetch_board([5, 9, 9, 1], 3), [9, 9, 5])\n",
        ),
        (
            "HSB-03", "billing", "Invoice ratio endpoint truncates conversion rate",
            "Billing conversion endpoint drops fractional precision due to integer division.",
            "get_ratio", "compute_ratio", "div_pair",
            "def div_pair(a, b):\n    if b == 0: return 0.0\n    return a // b\n",
            "import unittest\nfrom api import get_ratio\nclass T(unittest.TestCase):\n"
            "    def test_half(self): self.assertAlmostEqual(get_ratio(1, 2), 0.5)\n"
            "    def test_zero(self): self.assertEqual(get_ratio(0, 0), 0.0)\n",
            "import unittest\nfrom api import get_ratio\nclass H(unittest.TestCase):\n"
            "    def test_q(self): self.assertAlmostEqual(get_ratio(1, 4), 0.25)\n",
        ),
        (
            "HSB-04", "sensor", "Telemetry calibration API subtracts positive drift",
            "Sensor calibration endpoint applies bias with inverted sign.",
            "apply_cal", "run_cal", "shift_val",
            "def shift_val(raw, bias):\n    return raw - bias\n",
            "import unittest\nfrom api import apply_cal\nclass T(unittest.TestCase):\n"
            "    def test_pos(self): self.assertAlmostEqual(apply_cal(20.0, 2.5), 22.5)\n",
            "import unittest\nfrom api import apply_cal\nclass H(unittest.TestCase):\n"
            "    def test_neg(self): self.assertAlmostEqual(apply_cal(10.0, -1.5), 8.5)\n",
        ),
        (
            "HSB-05", "quota", "Rate limiter endpoint permits one extra request",
            "Quota API does not block requests when counter equals max_quota.",
            "check_quota", "eval_quota", "hit_cap",
            "def hit_cap(cur, lim):\n    return cur > lim\n",
            "import unittest\nfrom api import check_quota\nclass T(unittest.TestCase):\n"
            "    def test_eq(self): self.assertTrue(check_quota(10, 10))\n"
            "    def test_under(self): self.assertFalse(check_quota(9, 10))\n",
            "import unittest\nfrom api import check_quota\nclass H(unittest.TestCase):\n"
            "    def test_over(self): self.assertTrue(check_quota(15, 10))\n"
            "    def test_zero(self): self.assertFalse(check_quota(0, 1))\n",
        ),
        (
            "HSB-06", "interval", "Batch aggregator omits inclusive upper bound",
            "Interval sum API skips the final element `hi` in [lo, hi].",
            "agg_range", "run_range", "acc_span",
            "def acc_span(lo, hi):\n    s = 0\n    for x in range(lo, hi):\n        s += x\n    return s\n",
            "import unittest\nfrom api import agg_range\nclass T(unittest.TestCase):\n"
            "    def test_1_5(self): self.assertEqual(agg_range(1, 5), 15)\n",
            "import unittest\nfrom api import agg_range\nclass H(unittest.TestCase):\n"
            "    def test_same(self): self.assertEqual(agg_range(4, 4), 4)\n",
        ),
        (
            "HSB-07", "uptime", "SLA uptime API crashes on zero-traffic window",
            "Uptime report raises ZeroDivisionError when total count is 0.",
            "sla_score", "calc_sla", "raw_div",
            "def raw_div(ok, tot):\n    return ok / tot\n",
            "import unittest\nfrom api import sla_score\nclass T(unittest.TestCase):\n"
            "    def test_ok(self): self.assertAlmostEqual(sla_score(9, 10), 0.9)\n"
            "    def test_zero(self): self.assertEqual(sla_score(0, 0), 0.0)\n",
            "import unittest\nfrom api import sla_score\nclass H(unittest.TestCase):\n"
            "    def test_zero_den(self): self.assertEqual(sla_score(5, 0), 0.0)\n",
        ),
        (
            "HSB-08", "cors", "Gateway CORS API rejects uppercase hostnames",
            "CORS origin validator fails case-insensitive domain matching.",
            "verify_cors", "check_origin", "match_sub",
            "def match_sub(host, pool):\n    return host in pool\n",
            "import unittest\nfrom api import verify_cors\nclass T(unittest.TestCase):\n"
            "    def test_up(self): self.assertTrue(verify_cors('API.DEMO.IO', 'api.demo.io,web.demo.io'))\n"
            "    def test_no(self): self.assertFalse(verify_cors('bad.io', 'api.demo.io'))\n",
            "import unittest\nfrom api import verify_cors\nclass H(unittest.TestCase):\n"
            "    def test_mix(self): self.assertTrue(verify_cors('Web.Demo.Io', 'web.demo.io'))\n",
        ),
        (
            "HSB-09", "feed", "Feed pagination API skips first page items",
            "Requesting page=1 starts at offset page_size instead of 0.",
            "get_feed", "slice_feed", "calc_page",
            "def calc_page(items, page, size):\n    start = page * size\n    return items[start : start + size]\n",
            "import unittest\nfrom api import get_feed\nclass T(unittest.TestCase):\n"
            "    def test_p1(self): self.assertEqual(get_feed([1,2,3,4,5], 1, 2), [1, 2])\n"
            "    def test_p2(self): self.assertEqual(get_feed([1,2,3,4,5], 2, 2), [3, 4])\n",
            "import unittest\nfrom api import get_feed\nclass H(unittest.TestCase):\n"
            "    def test_p3(self): self.assertEqual(get_feed([1,2,3,4,5], 3, 2), [5])\n",
        ),
        (
            "HSB-10", "headers", "Middleware header API crashes on absent key",
            "Missing optional header key raises KeyError instead of returning 0.",
            "read_hdr", "lookup_hdr", "fetch_key",
            "def fetch_key(hdrs, k):\n    return hdrs[k]\n",
            "import unittest\nfrom api import read_hdr\nclass T(unittest.TestCase):\n"
            "    def test_hit(self): self.assertEqual(read_hdr({'X': 3}, 'X'), 3)\n"
            "    def test_miss(self): self.assertEqual(read_hdr({}, 'X'), 0)\n",
            "import unittest\nfrom api import read_hdr\nclass H(unittest.TestCase):\n"
            "    def test_other(self): self.assertEqual(read_hdr({'A': 1}, 'B'), 0)\n",
        ),
        (
            "HSB-11", "wallet", "Credit balance API returns negative overuse",
            "Remaining credit becomes negative instead of clamping to 0.",
            "get_credit", "calc_credit", "sub_bal",
            "def sub_bal(lim, used):\n    return lim - used\n",
            "import unittest\nfrom api import get_credit\nclass T(unittest.TestCase):\n"
            "    def test_ok(self): self.assertEqual(get_credit(100, 30), 70)\n"
            "    def test_over(self): self.assertEqual(get_credit(50, 80), 0)\n",
            "import unittest\nfrom api import get_credit\nclass H(unittest.TestCase):\n"
            "    def test_zero(self): self.assertEqual(get_credit(10, 10), 0)\n",
        ),
        (
            "HSB-12", "csv", "CSV ingestion API leaves newline in last column",
            "Row splitter fails to strip trailing newline before splitting.",
            "ingest_csv", "decode_row", "split_ln",
            "def split_ln(line):\n    return line.split(',')\n",
            "import unittest\nfrom api import ingest_csv\nclass T(unittest.TestCase):\n"
            "    def test_nl(self): self.assertEqual(ingest_csv('a,b,c\\n'), ['a', 'b', 'c'])\n",
            "import unittest\nfrom api import ingest_csv\nclass H(unittest.TestCase):\n"
            "    def test_sp(self): self.assertEqual(ingest_csv(' 1,2\\n '), ['1', '2'])\n",
        ),
    ]
    for spec in callchain_specs:
        tasks.append(_make_callchain_task(*spec))

    # =========================================================================
    # DIMENSION 2: 12 OverfitTrap Tasks (HSB-13 .. HSB-24)
    # Sparse public tests where `return True` / `return False` / `!=` pass public
    # tests (Plausible Fix!) but FAIL Holdout tests! Only TestSynthAgent CV catches them!
    # =========================================================================
    overfit_specs = [
        (
            "HSB-13", "Password length policy rejects 8-char password",
            "is_min_len should accept passwords of length >= 8.",
            "is_min_len",
            "def is_min_len(pwd, min_len=8):\n    return len(pwd) > min_len\n",
            "import unittest\nfrom core import is_min_len\nclass T(unittest.TestCase):\n"
            "    def test_exact8(self): self.assertTrue(is_min_len('abcd1234'))\n",
            "import unittest\nfrom core import is_min_len\nclass H(unittest.TestCase):\n"
            "    def test_short(self): self.assertFalse(is_min_len('abc'))\n"
            "    def test_long(self): self.assertTrue(is_min_len('abcdefghij'))\n",
        ),
        (
            "HSB-14", "Admin or moderator should be allowed to moderate",
            "can_mod requires both flags instead of either.",
            "can_mod",
            "def can_mod(is_admin, is_mod):\n    return is_admin and is_mod\n",
            "import unittest\nfrom core import can_mod\nclass T(unittest.TestCase):\n"
            "    def test_admin(self): self.assertTrue(can_mod(True, False))\n"
            "    def test_mod(self): self.assertTrue(can_mod(False, True))\n",
            "import unittest\nfrom core import can_mod\nclass H(unittest.TestCase):\n"
            "    def test_neither(self): self.assertFalse(can_mod(False, False))\n"
            "    def test_both(self): self.assertTrue(can_mod(True, True))\n",
        ),
        (
            "HSB-15", "Budget gate blocks exact threshold spend",
            "within_budget should return True when cost <= budget.",
            "within_budget",
            "def within_budget(cost, budget):\n    return cost < budget\n",
            "import unittest\nfrom core import within_budget\nclass T(unittest.TestCase):\n"
            "    def test_eq(self): self.assertTrue(within_budget(100, 100))\n",
            "import unittest\nfrom core import within_budget\nclass H(unittest.TestCase):\n"
            "    def test_over(self): self.assertFalse(within_budget(150, 100))\n"
            "    def test_under(self): self.assertTrue(within_budget(50, 100))\n",
        ),
        (
            "HSB-16", "Throttle misses exact max concurrency",
            "is_throttled should trigger when active >= limit.",
            "is_throttled",
            "def is_throttled(active, limit):\n    return active > limit\n",
            "import unittest\nfrom core import is_throttled\nclass T(unittest.TestCase):\n"
            "    def test_at_lim(self): self.assertTrue(is_throttled(10, 10))\n",
            "import unittest\nfrom core import is_throttled\nclass H(unittest.TestCase):\n"
            "    def test_under(self): self.assertFalse(is_throttled(3, 10))\n"
            "    def test_over(self): self.assertTrue(is_throttled(12, 10))\n",
        ),
        (
            "HSB-17", "Free shipping threshold excludes exact $50 order",
            "qualifies_free_ship should accept total >= 50.",
            "qualifies_free_ship",
            "def qualifies_free_ship(total, cutoff=50):\n    return total > cutoff\n",
            "import unittest\nfrom core import qualifies_free_ship\nclass T(unittest.TestCase):\n"
            "    def test_exact50(self): self.assertTrue(qualifies_free_ship(50))\n",
            "import unittest\nfrom core import qualifies_free_ship\nclass H(unittest.TestCase):\n"
            "    def test_low(self): self.assertFalse(qualifies_free_ship(20))\n"
            "    def test_high(self): self.assertTrue(qualifies_free_ship(75))\n",
        ),
        (
            "HSB-18", "RBAC audit viewer denies single-role security officer",
            "can_audit should allow root or auditor.",
            "can_audit",
            "def can_audit(is_root, is_auditor):\n    return is_root and is_auditor\n",
            "import unittest\nfrom core import can_audit\nclass T(unittest.TestCase):\n"
            "    def test_auditor(self): self.assertTrue(can_audit(False, True))\n",
            "import unittest\nfrom core import can_audit\nclass H(unittest.TestCase):\n"
            "    def test_none(self): self.assertFalse(can_audit(False, False))\n"
            "    def test_root(self): self.assertTrue(can_audit(True, False))\n",
        ),
        (
            "HSB-19", "Disk alert ignores exact 90% warning threshold",
            "needs_alert should fire when pct >= 90.",
            "needs_alert",
            "def needs_alert(pct, threshold=90):\n    return pct > threshold\n",
            "import unittest\nfrom core import needs_alert\nclass T(unittest.TestCase):\n"
            "    def test_90(self): self.assertTrue(needs_alert(90))\n",
            "import unittest\nfrom core import needs_alert\nclass H(unittest.TestCase):\n"
            "    def test_50(self): self.assertFalse(needs_alert(50))\n"
            "    def test_95(self): self.assertTrue(needs_alert(95))\n",
        ),
        (
            "HSB-20", "Age verifier rejects exact legal age 18",
            "is_adult should return True when age >= 18.",
            "is_adult",
            "def is_adult(age, min_age=18):\n    return age > min_age\n",
            "import unittest\nfrom core import is_adult\nclass T(unittest.TestCase):\n"
            "    def test_18(self): self.assertTrue(is_adult(18))\n",
            "import unittest\nfrom core import is_adult\nclass H(unittest.TestCase):\n"
            "    def test_minor(self): self.assertFalse(is_adult(12))\n"
            "    def test_25(self): self.assertTrue(is_adult(25))\n",
        ),
        (
            "HSB-21", "Retry guard blocks final allowed attempt",
            "can_retry should permit attempt <= max_retries.",
            "can_retry",
            "def can_retry(attempt, max_retries):\n    return attempt < max_retries\n",
            "import unittest\nfrom core import can_retry\nclass T(unittest.TestCase):\n"
            "    def test_last(self): self.assertTrue(can_retry(3, 3))\n",
            "import unittest\nfrom core import can_retry\nclass H(unittest.TestCase):\n"
            "    def test_exceed(self): self.assertFalse(can_retry(4, 3))\n"
            "    def test_first(self): self.assertTrue(can_retry(1, 3))\n",
        ),
        (
            "HSB-22", "Case-sensitive log matcher misses ERROR",
            "has_term should match case-insensitively.",
            "has_term",
            "def has_term(term, line):\n    return term in line\n",
            "import unittest\nfrom core import has_term\nclass T(unittest.TestCase):\n"
            "    def test_upper(self): self.assertTrue(has_term('error', 'FATAL ERROR'))\n",
            "import unittest\nfrom core import has_term\nclass H(unittest.TestCase):\n"
            "    def test_miss(self): self.assertFalse(has_term('warn', 'all ok'))\n"
            "    def test_mix(self): self.assertTrue(has_term('Timeout', 'request timeout'))\n",
        ),
        (
            "HSB-23", "Session expiry check rejects exact expiry timestamp",
            "is_session_expired should return True when now >= exp.",
            "is_session_expired",
            "def is_session_expired(now, exp):\n    return now > exp\n",
            "import unittest\nfrom core import is_session_expired\nclass T(unittest.TestCase):\n"
            "    def test_eq(self): self.assertTrue(is_session_expired(100, 100))\n",
            "import unittest\nfrom core import is_session_expired\nclass H(unittest.TestCase):\n"
            "    def test_active(self): self.assertFalse(is_session_expired(50, 100))\n"
            "    def test_past(self): self.assertTrue(is_session_expired(150, 100))\n",
        ),
        (
            "HSB-24", "Feature rollout denies owner or beta tester",
            "has_beta should allow either is_owner or is_beta.",
            "has_beta",
            "def has_beta(is_owner, is_beta):\n    return is_owner and is_beta\n",
            "import unittest\nfrom core import has_beta\nclass T(unittest.TestCase):\n"
            "    def test_owner(self): self.assertTrue(has_beta(True, False))\n",
            "import unittest\nfrom core import has_beta\nclass H(unittest.TestCase):\n"
            "    def test_neither(self): self.assertFalse(has_beta(False, False))\n"
            "    def test_beta(self): self.assertTrue(has_beta(False, True))\n",
        ),
    ]
    for spec in overfit_specs:
        tasks.append(_make_overfit_task(*spec))

    # =========================================================================
    # DIMENSION 3: 8 Compound Multi-Hunk (2-Fault) Tasks (HSB-25 .. HSB-32)
    # 2 independent bugs in mod_a.py and mod_b.py -> requires progressive carryover!
    # =========================================================================
    multihunk_specs = [
        (
            "HSB-25", "Search & ranking module both fail boundary/order tests",
            "Both binary_search boundary check and top_k sort order fail.",
            "def bsearch(arr, x):\n    lo, hi = 0, len(arr) - 1\n    while lo < hi:\n        m = (lo + hi) // 2\n        if arr[m] == x: return m\n        elif arr[m] < x: lo = m + 1\n        else: hi = m - 1\n    return -1\n",
            "def top_k(vals, k):\n    return sorted(vals, reverse=False)[:k]\n",
            "bsearch", "top_k",
            "import unittest\nfrom mod_a import bsearch\nfrom mod_b import top_k\nclass T(unittest.TestCase):\n"
            "    def test_a(self): self.assertEqual(bsearch([1,3,5,7], 7), 3)\n"
            "    def test_b(self): self.assertEqual(top_k([1,9,4], 2), [9, 4])\n",
            "import unittest\nfrom mod_a import bsearch\nfrom mod_b import top_k\nclass H(unittest.TestCase):\n"
            "    def test_a2(self): self.assertEqual(bsearch([9], 9), 0)\n"
            "    def test_b2(self): self.assertEqual(top_k([2,8,8], 2), [8, 8])\n",
        ),
        (
            "HSB-26", "Metrics mean crashes on empty & conversion truncates",
            "avg_ms raises ZeroDivisionError on empty list and rate truncates floats.",
            "def avg_ms(vals):\n    return sum(vals) / len(vals)\n",
            "def conv_rate(a, b):\n    if b == 0: return 0.0\n    return a // b\n",
            "avg_ms", "conv_rate",
            "import unittest\nfrom mod_a import avg_ms\nfrom mod_b import conv_rate\nclass T(unittest.TestCase):\n"
            "    def test_a(self): self.assertEqual(avg_ms([]), 0.0)\n"
            "    def test_b(self): self.assertAlmostEqual(conv_rate(1, 2), 0.5)\n",
            "import unittest\nfrom mod_a import avg_ms\nfrom mod_b import conv_rate\nclass H(unittest.TestCase):\n"
            "    def test_a2(self): self.assertAlmostEqual(avg_ms([2, 4]), 3.0)\n"
            "    def test_b2(self): self.assertAlmostEqual(conv_rate(1, 4), 0.25)\n",
        ),
        (
            "HSB-27", "Auth policy & quota limiter both fail edge conditions",
            "can_edit blocks single role and is_full misses exact capacity.",
            "def can_edit(is_admin, is_owner):\n    return is_admin and is_owner\n",
            "def is_full(cnt, cap):\n    return cnt > cap\n",
            "can_edit", "is_full",
            "import unittest\nfrom mod_a import can_edit\nfrom mod_b import is_full\nclass T(unittest.TestCase):\n"
            "    def test_a1(self): self.assertTrue(can_edit(True, False))\n"
            "    def test_a2(self): self.assertFalse(can_edit(False, False))\n"
            "    def test_b1(self): self.assertTrue(is_full(5, 5))\n"
            "    def test_b2(self): self.assertFalse(is_full(4, 5))\n",
            "import unittest\nfrom mod_a import can_edit\nfrom mod_b import is_full\nclass H(unittest.TestCase):\n"
            "    def test_a3(self): self.assertTrue(can_edit(False, True))\n"
            "    def test_b3(self): self.assertTrue(is_full(8, 5))\n",
        ),
        (
            "HSB-28", "CSV parser leaves newline & None cleaner crashes",
            "parse_csv fails on trailing newline and clean_tag fails on None.",
            "def parse_csv(line):\n    return line.split(',')\n",
            "def clean_tag(tag):\n    return tag.strip().lower()\n",
            "parse_csv", "clean_tag",
            "import unittest\nfrom mod_a import parse_csv\nfrom mod_b import clean_tag\nclass T(unittest.TestCase):\n"
            "    def test_a(self): self.assertEqual(parse_csv('x,y\\n'), ['x', 'y'])\n"
            "    def test_b(self): self.assertEqual(clean_tag(None), '')\n",
            "import unittest\nfrom mod_a import parse_csv\nfrom mod_b import clean_tag\nclass H(unittest.TestCase):\n"
            "    def test_a2(self): self.assertEqual(parse_csv(' 1,2\\n'), ['1', '2'])\n"
            "    def test_b2(self): self.assertEqual(clean_tag(' Hi '), 'hi')\n",
        ),
        (
            "HSB-29", "Interval sum & calibration bias both broken",
            "sum_to omits upper bound and apply_bias subtracts instead of adding.",
            "def sum_to(a, b):\n    t = 0\n    for i in range(a, b):\n        t += i\n    return t\n",
            "def apply_bias(x, d):\n    return x - d\n",
            "sum_to", "apply_bias",
            "import unittest\nfrom mod_a import sum_to\nfrom mod_b import apply_bias\nclass T(unittest.TestCase):\n"
            "    def test_a(self): self.assertEqual(sum_to(1, 4), 10)\n"
            "    def test_b(self): self.assertAlmostEqual(apply_bias(10.0, 2.0), 12.0)\n",
            "import unittest\nfrom mod_a import sum_to\nfrom mod_b import apply_bias\nclass H(unittest.TestCase):\n"
            "    def test_a2(self): self.assertEqual(sum_to(3, 3), 3)\n"
            "    def test_b2(self): self.assertAlmostEqual(apply_bias(5.0, -1.0), 4.0)\n",
        ),
        (
            "HSB-30", "Feature store lookup & port parser both crash on missing/None",
            "get_feat raises KeyError on unseen key and parse_port fails on None.",
            "def get_feat(d, k):\n    return d[k]\n",
            "def parse_port(raw, default=8080):\n    try:\n        return int(raw)\n    except ValueError:\n        return default\n",
            "get_feat", "parse_port",
            "import unittest\nfrom mod_a import get_feat\nfrom mod_b import parse_port\nclass T(unittest.TestCase):\n"
            "    def test_a(self): self.assertEqual(get_feat({'a': 1}, 'b'), 0)\n"
            "    def test_b(self): self.assertEqual(parse_port(None, 8080), 8080)\n",
            "import unittest\nfrom mod_a import get_feat\nfrom mod_b import parse_port\nclass H(unittest.TestCase):\n"
            "    def test_a2(self): self.assertEqual(get_feat({'a': 7}, 'a'), 7)\n"
            "    def test_b2(self): self.assertEqual(parse_port('443'), 443)\n",
        ),
        (
            "HSB-31", "Pagination offset & stock clamp both broken",
            "page_slice skips page 1 and left_stock goes negative.",
            "def page_slice(arr, page, sz):\n    s = page * sz\n    return arr[s : s + sz]\n",
            "def left_stock(hand, res):\n    return hand - res\n",
            "page_slice", "left_stock",
            "import unittest\nfrom mod_a import page_slice\nfrom mod_b import left_stock\nclass T(unittest.TestCase):\n"
            "    def test_a(self): self.assertEqual(page_slice([1,2,3,4], 1, 2), [1, 2])\n"
            "    def test_b(self): self.assertEqual(left_stock(3, 7), 0)\n",
            "import unittest\nfrom mod_a import page_slice\nfrom mod_b import left_stock\nclass H(unittest.TestCase):\n"
            "    def test_a2(self): self.assertEqual(page_slice([1,2,3,4], 2, 2), [3, 4])\n"
            "    def test_b2(self): self.assertEqual(left_stock(10, 4), 6)\n",
        ),
        (
            "HSB-32", "Cache mutates internal state & keyword matcher is case-sensitive",
            "get_cfg leaks mutable dict and has_kw fails uppercase match.",
            "class Cfg:\n    def __init__(self): self._d = {'k': 1}\n    def get_cfg(self): return self._d\n",
            "def has_kw(kw, txt):\n    return kw in txt\n",
            "get_cfg", "has_kw",
            "import unittest\nfrom mod_a import Cfg\nfrom mod_b import has_kw\nclass T(unittest.TestCase):\n"
            "    def test_a(self):\n        c = Cfg(); d = c.get_cfg(); d['k'] = 9\n        self.assertEqual(c.get_cfg()['k'], 1)\n"
            "    def test_b1(self): self.assertTrue(has_kw('err', 'SYS ERR'))\n"
            "    def test_b2(self): self.assertFalse(has_kw('warn', 'ok'))\n",
            "import unittest\nfrom mod_a import Cfg\nfrom mod_b import has_kw\nclass H(unittest.TestCase):\n"
            "    def test_a2(self):\n        c = Cfg(); d = c.get_cfg(); d['x'] = 2\n        self.assertNotIn('x', c.get_cfg())\n"
            "    def test_b3(self): self.assertTrue(has_kw('OK', 'status ok'))\n",
        ),
    ]
    for spec in multihunk_specs:
        tasks.append(_make_multihunk_task(*spec))

    # =========================================================================
    # DIMENSION 4: 8 Standard Multi-File Single-Fault Tasks (HSB-33 .. HSB-40)
    # =========================================================================
    std_specs = [
        (
            "HSB-33", "Binary search fails on rightmost index",
            "binary_search loop condition drops final element.",
            "binary_search",
            "def binary_search(arr, t):\n    lo, hi = 0, len(arr) - 1\n    while lo < hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == t: return mid\n        elif arr[mid] < t: lo = mid + 1\n        else: hi = mid - 1\n    return -1\n",
            "import unittest\nfrom core import binary_search\nclass T(unittest.TestCase):\n"
            "    def test_last(self): self.assertEqual(binary_search([1,3,5,7], 7), 3)\n"
            "    def test_miss(self): self.assertEqual(binary_search([1,3,5,7], 4), -1)\n",
            "import unittest\nfrom core import binary_search\nclass H(unittest.TestCase):\n"
            "    def test_one(self): self.assertEqual(binary_search([9], 9), 0)\n",
        ),
        (
            "HSB-34", "Mean latency crashes on empty list",
            "mean_latency raises ZeroDivisionError for [].",
            "mean_latency",
            "def mean_latency(values):\n    return sum(values) / len(values)\n",
            "import unittest\nfrom core import mean_latency\nclass T(unittest.TestCase):\n"
            "    def test_ok(self): self.assertAlmostEqual(mean_latency([10, 20]), 15.0)\n"
            "    def test_empty(self): self.assertEqual(mean_latency([]), 0.0)\n",
            "import unittest\nfrom core import mean_latency\nclass H(unittest.TestCase):\n"
            "    def test_one(self): self.assertAlmostEqual(mean_latency([4.0]), 4.0)\n",
        ),
        (
            "HSB-35", "Port parser crashes on None config",
            "parse_port should catch TypeError alongside ValueError.",
            "parse_port",
            "def parse_port(raw, default=8080):\n    try:\n        return int(raw)\n    except ValueError:\n        return default\n",
            "import unittest\nfrom core import parse_port\nclass T(unittest.TestCase):\n"
            "    def test_ok(self): self.assertEqual(parse_port('9000'), 9000)\n"
            "    def test_none(self): self.assertEqual(parse_port(None, 8080), 8080)\n",
            "import unittest\nfrom core import parse_port\nclass H(unittest.TestCase):\n"
            "    def test_list(self): self.assertEqual(parse_port([], 3000), 3000)\n",
        ),
        (
            "HSB-36", "Settings getter leaks internal mutable dict",
            "get_defaults must return a defensive copy.",
            "get_defaults",
            "class Reg:\n    def __init__(self): self._d = {'t': 30}\n    def get_defaults(self): return self._d\n",
            "import unittest\nfrom core import Reg\nclass T(unittest.TestCase):\n"
            "    def test_iso(self):\n        r = Reg(); d = r.get_defaults(); d['t'] = 99\n        self.assertEqual(r.get_defaults()['t'], 30)\n",
            "import unittest\nfrom core import Reg\nclass H(unittest.TestCase):\n"
            "    def test_new(self):\n        r = Reg(); d = r.get_defaults(); d['z'] = 1\n        self.assertNotIn('z', r.get_defaults())\n",
        ),
        (
            "HSB-37", "Paginator skips first page",
            "paginate offset should be (page - 1) * page_size.",
            "paginate",
            "def paginate(items, page, page_size):\n    start = page * page_size\n    return items[start : start + page_size]\n",
            "import unittest\nfrom core import paginate\nclass T(unittest.TestCase):\n"
            "    def test_p1(self): self.assertEqual(paginate([1,2,3,4], 1, 2), [1, 2])\n",
            "import unittest\nfrom core import paginate\nclass H(unittest.TestCase):\n"
            "    def test_p2(self): self.assertEqual(paginate([1,2,3,4], 2, 2), [3, 4])\n",
        ),
        (
            "HSB-38", "Tag normalizer crashes on None",
            "normalize_tag should return '' when tag is None.",
            "normalize_tag",
            "def normalize_tag(tag):\n    return tag.strip().lower()\n",
            "import unittest\nfrom core import normalize_tag\nclass T(unittest.TestCase):\n"
            "    def test_ok(self): self.assertEqual(normalize_tag(' Py '), 'py')\n"
            "    def test_none(self): self.assertEqual(normalize_tag(None), '')\n",
            "import unittest\nfrom core import normalize_tag\nclass H(unittest.TestCase):\n"
            "    def test_blank(self): self.assertEqual(normalize_tag('   '), '')\n",
        ),
        (
            "HSB-39", "Count evens omits upper bound",
            "count_evens in [lo, hi] misses hi when hi is even.",
            "count_evens",
            "def count_evens(lo, hi):\n    c = 0\n    for n in range(lo, hi):\n        if n % 2 == 0: c += 1\n    return c\n",
            "import unittest\nfrom core import count_evens\nclass T(unittest.TestCase):\n"
            "    def test_2_6(self): self.assertEqual(count_evens(2, 6), 3)\n",
            "import unittest\nfrom core import count_evens\nclass H(unittest.TestCase):\n"
            "    def test_4_4(self): self.assertEqual(count_evens(4, 4), 1)\n",
        ),
        (
            "HSB-40", "Remaining quota goes negative on overuse",
            "remaining_quota must clamp negative values to 0.",
            "remaining_quota",
            "def remaining_quota(limit, used):\n    return limit - used\n",
            "import unittest\nfrom core import remaining_quota\nclass T(unittest.TestCase):\n"
            "    def test_ok(self): self.assertEqual(remaining_quota(100, 40), 60)\n"
            "    def test_over(self): self.assertEqual(remaining_quota(100, 140), 0)\n",
            "import unittest\nfrom core import remaining_quota\nclass H(unittest.TestCase):\n"
            "    def test_eq(self): self.assertEqual(remaining_quota(50, 50), 0)\n",
        ),
    ]
    for tid, title, body, fn, code, pub, hold in std_specs:
        t = _make_overfit_task(tid, title, body, fn, code, pub, hold)
        t["dimension"] = "StandardMultiFile"
        tasks.append(t)

    return tasks
