# ruff: noqa: N999
"""Stage 17: SWE-bench Verified Pure-Python Task Selection & Gold Bidirectional Harness Verification.

Verifies candidate tasks from official `princeton-nlp/SWE-bench_Verified` on D-drive isolated
git worktrees + Python 3.11 sandbox venv:
  1. Base-Commit Check (`model_patch=""`):
     - Official `test_patch` applies cleanly;
     - `f2p_passed == 0` (or `< f2p_total`) AND `p2p_passed == p2p_total` (100% baseline P2P green).
  2. Gold-Patch Check (`model_patch=gold_patch`):
     - Official `patch` + `test_patch` apply cleanly;
     - `f2p_passed == f2p_total` AND `p2p_passed == p2p_total` (`resolved == True`).

Outputs (exclusively under `data/swebench/`):
  - `verification_audit.jsonl`: All audited tasks (checkpointed & resumable)
  - `verified_pool.jsonl`     : All tasks passing bidirectional gold verification
  - `smoke10.jsonl`           : Stratified 10-task smoke subset (balanced single-file & multi-file across repos)
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("HF_HOME", str(PROJECT_ROOT / ".cache_d" / "hf"))
os.environ.setdefault("TMP", str(PROJECT_ROOT / ".cache_d" / "tmp"))
os.environ.setdefault("TEMP", str(PROJECT_ROOT / ".cache_d" / "tmp"))

from datasets import load_dataset

from src.swebench_acr.harness import evaluate_official_harness, extract_diff_files
from src.utils import append_jsonl_record, load_jsonl, write_jsonl

SWEBENCH_DATA_DIR = PROJECT_ROOT / "data" / "swebench"
AUDIT_PATH = SWEBENCH_DATA_DIR / "verification_audit.jsonl"
POOL_PATH = SWEBENCH_DATA_DIR / "verified_pool.jsonl"
SMOKE10_PATH = SWEBENCH_DATA_DIR / "smoke10.jsonl"

SUPPORTED_REPO_VERSIONS: dict[str, set[str]] = {
    "django/django": {"4.0", "4.1", "4.2", "5.0"},
    "sympy/sympy": {"1.7", "1.8", "1.9", "1.10", "1.11", "1.12"},
    "pytest-dev/pytest": {"6.0", "6.2", "6.3", "7.2"},
    "psf/requests": {"2.26", "2.27"},
}


def _build_candidate_queue(ds_rows: list[dict[str, Any]], seed: int = 42) -> list[dict[str, Any]]:
    """Build deterministic repo-stratified candidate queue prioritizing multi-file + diverse difficulties."""
    rng = random.Random(seed)
    filtered: list[dict[str, Any]] = []
    for row in ds_rows:
        repo = str(row["repo"])
        ver = str(row["version"])
        if repo not in SUPPORTED_REPO_VERSIONS or ver not in SUPPORTED_REPO_VERSIONS[repo]:
            continue
        gold_files = extract_diff_files(str(row["patch"]))
        item = dict(row)
        item["gold_files_count"] = len(gold_files)
        item["is_multifile_gold"] = int(len(gold_files) > 1)
        filtered.append(item)

    # Group by (is_multifile_gold, repo) and interleave round-robin so small repos & multi-file tasks enter early
    buckets: dict[tuple[int, str], list[dict[str, Any]]] = {}
    for item in filtered:
        key = (int(item["is_multifile_gold"]), str(item["repo"]))
        buckets.setdefault(key, []).append(item)

    for key in sorted(buckets.keys()):
        buckets[key].sort(key=lambda r: str(r["instance_id"]))
        rng.shuffle(buckets[key])

    # Interleave multi-file buckets first, then single-file buckets across repos
    ordered: list[dict[str, Any]] = []
    for mf_flag in (1, 0):
        repo_keys = [k for k in sorted(buckets.keys()) if k[0] == mf_flag]
        max_len = max((len(buckets[k]) for k in repo_keys), default=0)
        for idx in range(max_len):
            for k in repo_keys:
                if idx < len(buckets[k]):
                    ordered.append(buckets[k][idx])
    return ordered


def select_smoke10(verified_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deterministically select 10 diverse verified tasks (targeting ~5 multi-file + ~5 single-file across repos)."""
    if len(verified_rows) <= 10:
        return list(verified_rows)

    selected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    multifile = [r for r in verified_rows if int(r.get("is_multifile_gold", 0)) == 1]
    singlefile = [r for r in verified_rows if int(r.get("is_multifile_gold", 0)) == 0]

    # 1. Pick up to 5 multi-file tasks across distinct repos first
    for pass_idx in range(5):
        for repo in sorted(SUPPORTED_REPO_VERSIONS.keys()):
            cands = [r for r in multifile if r["repo"] == repo and r["instance_id"] not in seen_ids]
            if cands and len(selected) < 5:
                selected.append(cands[0])
                seen_ids.add(cands[0]["instance_id"])
        if len(selected) >= 5 or pass_idx > len(multifile):
            break

    # 2. Fill remaining slots up to 10 across repos from single-file (and remaining multi-file)
    for pool in (singlefile, multifile):
        for _ in range(10):
            added = False
            for repo in sorted(SUPPORTED_REPO_VERSIONS.keys()):
                cands = [r for r in pool if r["repo"] == repo and r["instance_id"] not in seen_ids]
                if cands and len(selected) < 10:
                    selected.append(cands[0])
                    seen_ids.add(cands[0]["instance_id"])
                    added = True
            if len(selected) >= 10 or not added:
                break

    return selected[:10]


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify SWE-bench Verified tasks natively on D-drive sandbox.")
    parser.add_argument("--target-verified", type=int, default=16, help="Stop once N verified tasks are collected.")
    parser.add_argument("--max-audit", type=int, default=45, help="Maximum candidate tasks to audit in this run.")
    parser.add_argument("--timeout", type=float, default=90.0, help="Per-evaluation test timeout seconds.")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    SWEBENCH_DATA_DIR.mkdir(parents=True, exist_ok=True)
    ds = load_dataset("princeton-nlp/SWE-bench_Verified", split="test")
    ds_by_id: dict[str, dict[str, Any]] = {str(r["instance_id"]): dict(r) for r in ds}

    existing_audits = load_jsonl(AUDIT_PATH) if AUDIT_PATH.exists() else []
    audited_by_id: dict[str, dict[str, Any]] = {str(r["instance_id"]): r for r in existing_audits}

    verified_ids: list[str] = [
        iid for iid, rec in audited_by_id.items() if bool(rec.get("bidirectional_verified"))
    ]
    print(f"[Init] Existing audited={len(audited_by_id)}, already verified={len(verified_ids)}")

    queue = _build_candidate_queue(list(ds_by_id.values()), seed=args.seed)
    audited_now = 0

    for cand in queue:
        if len(verified_ids) >= args.target_verified or audited_now >= args.max_audit:
            break
        iid = str(cand["instance_id"])
        if iid in audited_by_id:
            continue

        audited_now += 1
        repo = str(cand["repo"])
        mf = int(cand["is_multifile_gold"])
        print(
            f"[{audited_now}] Auditing {iid} ({repo} v{cand['version']}, "
            f"gold_files={cand['gold_files_count']}, diff={cand['difficulty']})..."
        )

        # Step 1: Base commit must FAIL F2P and PASS 100% P2P
        base_res = evaluate_official_harness(cand, model_patch="", worker_tag="verify0", timeout=args.timeout)
        base_ok = (
            base_res.patch_applied
            and (not base_res.timed_out)
            and base_res.f2p_total > 0
            and base_res.f2p_passed == 0
            and base_res.p2p_passed == base_res.p2p_total
        )

        gold_res_dict: dict[str, Any] | None = None
        gold_ok = False
        if base_ok:
            # Step 2: Official Gold patch must PASS 100% F2P and 100% P2P
            gold_res = evaluate_official_harness(
                cand,
                model_patch=str(cand["patch"]),
                worker_tag="verify0",
                timeout=args.timeout,
            )
            gold_res_dict = gold_res.to_dict()
            gold_ok = bool(gold_res.resolved)

        verified = bool(base_ok and gold_ok)
        audit_rec = {
            "instance_id": iid,
            "repo": repo,
            "version": cand["version"],
            "difficulty": cand["difficulty"],
            "gold_files_count": cand["gold_files_count"],
            "is_multifile_gold": mf,
            "bidirectional_verified": verified,
            "base_check_ok": base_ok,
            "gold_check_ok": gold_ok,
            "base_eval": base_res.to_dict(),
            "gold_eval": gold_res_dict,
        }
        append_jsonl_record(AUDIT_PATH, audit_rec)
        audited_by_id[iid] = audit_rec

        if verified:
            verified_ids.append(iid)
            print(
                f"  -> VERIFIED ({len(verified_ids)}/{args.target_verified})! "
                f"F2P=0->{gold_res_dict['f2p_passed']}/{base_res.f2p_total}, "
                f"P2P={base_res.p2p_passed}/{base_res.p2p_total} ({base_res.eval_sec:.1f}s)"
            )
        else:
            reason = (
                f"base F2P={base_res.f2p_passed}/{base_res.f2p_total}, P2P={base_res.p2p_passed}/{base_res.p2p_total}"
                if not base_ok
                else f"gold F2P={gold_res_dict['f2p_passed']}/{gold_res_dict['f2p_total']}, P2P={gold_res_dict['p2p_passed']}/{gold_res_dict['p2p_total']}"
            )
            print(f"  -> Skipped ({reason})")

    # Export full verified_pool.jsonl and smoke10.jsonl
    verified_records: list[dict[str, Any]] = []
    for iid in verified_ids:
        if iid in ds_by_id:
            row = dict(ds_by_id[iid])
            gold_files = extract_diff_files(str(row["patch"]))
            row["gold_files_count"] = len(gold_files)
            row["is_multifile_gold"] = int(len(gold_files) > 1)
            verified_records.append(row)

    write_jsonl(POOL_PATH, verified_records)
    smoke10 = select_smoke10(verified_records)
    write_jsonl(SMOKE10_PATH, smoke10)

    print("\n=== Verification Summary ===")
    print(f"Total verified pool: {len(verified_records)} -> {POOL_PATH}")
    print(f"  By repo      : {dict(Counter(r['repo'] for r in verified_records))}")
    print(f"  Multi-file   : {sum(r['is_multifile_gold'] for r in verified_records)}/{len(verified_records)}")
    print(f"Smoke-10 subset: {len(smoke10)} -> {SMOKE10_PATH}")
    print(f"  Smoke repos  : {dict(Counter(r['repo'] for r in smoke10))}")
    print(f"  Smoke MF     : {sum(r['is_multifile_gold'] for r in smoke10)}/{len(smoke10)}")
    print(f"  Smoke Diff   : {dict(Counter(r['difficulty'] for r in smoke10))}")


if __name__ == "__main__":
    main()
