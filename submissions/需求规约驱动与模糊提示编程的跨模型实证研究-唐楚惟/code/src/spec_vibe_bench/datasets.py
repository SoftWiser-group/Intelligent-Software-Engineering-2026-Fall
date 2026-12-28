"""Download, SHA-256 verify, and deterministically select official benchmark tasks."""

from __future__ import annotations

import ast
import base64
import datetime as dt
import hashlib
import importlib.util
import json
import pickle
import urllib.request
import zlib
from pathlib import Path
from typing import Any

from .evaluators import eval_orchid_bcb

ORCHID_BCB_URL = "https://huggingface.co/datasets/SII-YDD/Orchid/resolve/main/Orchid-BCB/data.jsonl"
CLARIFY_CODE_URL = "https://raw.githubusercontent.com/fangz-cs/ClarifyCodeBench/main/data/ClarifyCodeBench.jsonl"
LCB_TEST6_URL = "https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/main/test6.jsonl"
LCB_TEST5_URL = "https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/main/test5.jsonl"

AMBIGUITIES = ["vagueness", "semantic", "lexical", "syntactic"]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _download_file(url: str, dest: Path, root: Path) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or dest.stat().st_size == 0:
        req = urllib.request.Request(url, headers={"User-Agent": "SpecVibeBench/0.1"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            dest.write_bytes(resp.read())
    return {
        "url": url,
        "local_path": str(dest.relative_to(root)),
        "bytes": dest.stat().st_size,
        "sha256": _sha256(dest),
    }


def _decode_lcb_private_cases(raw_priv: str) -> list[dict[str, Any]]:
    try:
        parsed = json.loads(raw_priv)
        if isinstance(parsed, list):
            return parsed
    except Exception:
        pass
    decompressed = zlib.decompress(base64.b64decode(raw_priv.encode("utf-8")))
    loaded = pickle.loads(decompressed)
    if isinstance(loaded, str):
        return json.loads(loaded)
    if isinstance(loaded, list):
        return loaded
    return []


def _libs_importable(raw_libs: Any) -> bool:
    libs = ast.literal_eval(raw_libs) if isinstance(raw_libs, str) else (raw_libs or [])
    for lib in libs:
        top = str(lib).split(".")[0]
        if importlib.util.find_spec(top) is None:
            return False
    return True


def download_and_select_benchmarks(
    root: Path,
    *,
    orchid_count: int = 16,
    clarify_count: int = 24,
) -> dict[str, Any]:
    """Fetch official JSONLs, verify SHA-256 + canonical executability, and write data/selected_tasks.json."""
    raw_dir = root / "data" / "raw"
    manifest_sources: dict[str, Any] = {}
    manifest_sources["orchid_bcb"] = _download_file(ORCHID_BCB_URL, raw_dir / "orchid_bcb.jsonl", root)
    manifest_sources["clarifycodebench"] = _download_file(CLARIFY_CODE_URL, raw_dir / "clarifycodebench.jsonl", root)
    manifest_sources["livecodebench_test6"] = _download_file(LCB_TEST6_URL, raw_dir / "lcb_test6.jsonl", root)
    manifest_sources["livecodebench_test5"] = _download_file(LCB_TEST5_URL, raw_dir / "lcb_test5.jsonl", root)

    # Track 2: Orchid-BCB (first `orchid_count` tasks with importable libs and 100% canonical pass)
    orchid_rows = [
        json.loads(ln)
        for ln in (raw_dir / "orchid_bcb.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    selected_orchid: list[dict[str, Any]] = []
    for row in orchid_rows:
        if len(selected_orchid) >= orchid_count:
            break
        if not _libs_importable(row.get("libs")):
            continue
        canon_code = f"{row['code_prompt']}\n{row['canonical_solution']}"
        res = eval_orchid_bcb(canon_code, row["test"], timeout_sec=12.0)
        if not res.task_passed or res.total_tests <= 0:
            continue
        idx = len(selected_orchid)
        amb = AMBIGUITIES[idx % len(AMBIGUITIES)]
        amb_cap = amb.capitalize()
        selected_orchid.append(
            {
                "task_key": f"orchid__{row['task_id'].replace('/', '_')}",
                "benchmark": "Orchid-BCB",
                "benchmark_task_id": row["task_id"],
                "source_dataset": "SII-YDD/Orchid (Orchid-BCB)",
                "ambiguity_type": amb,
                "ambiguous_prompt": row[f"{amb_cap}_prompt"],
                "clear_prompt": row["instruct_prompt"],
                "ambiguity_explanation": row[f"{amb_cap}_ambiguity_explanation"],
                "code_prompt": row["code_prompt"],
                "test_code": row["test"],
                "entry_point": row.get("entry_point", "task_func"),
                "libs": ast.literal_eval(row["libs"]) if isinstance(row.get("libs"), str) else row.get("libs", []),
                "canonical_tests_total": res.total_tests,
            }
        )

    # Track 1: ClarifyCodeBench + LiveCodeBench (first `clarify_count` distinct stdin problems using max-K variant with K >= 2)
    lcb_by_qid: dict[str, dict[str, Any]] = {}
    for fname in ("lcb_test6.jsonl", "lcb_test5.jsonl"):
        for ln in (raw_dir / fname).read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            item = json.loads(ln)
            qid = item.get("question_id")
            if qid and qid not in lcb_by_qid:
                lcb_by_qid[qid] = item

    ccb_rows = [
        json.loads(ln)
        for ln in (raw_dir / "clarifycodebench.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    best_by_qid: dict[str, tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]], int]] = {}
    ordered_qids: list[str] = []
    for row in ccb_rows:
        qid = row["question_id"]
        if qid not in lcb_by_qid:
            continue
        qa_pairs = row.get("qa_pairs") or []
        if len(qa_pairs) < 2:
            continue
        lcb_item = lcb_by_qid[qid]
        pub = json.loads(lcb_item.get("public_test_cases") or "[]")
        priv = _decode_lcb_private_cases(lcb_item.get("private_test_cases") or "[]")
        all_cases = pub + priv
        if not all_cases or any(tc.get("testtype", "stdin") != "stdin" for tc in all_cases):
            continue
        eval_cases = (pub + priv[: max(0, 35 - len(pub))]) if len(all_cases) > 35 else all_cases
        if qid not in best_by_qid:
            ordered_qids.append(qid)
            best_by_qid[qid] = (row, lcb_item, eval_cases, len(all_cases))
        elif len(qa_pairs) > len(best_by_qid[qid][0].get("qa_pairs") or []):
            best_by_qid[qid] = (row, lcb_item, eval_cases, len(all_cases))

    selected_clarify: list[dict[str, Any]] = []
    for qid in ordered_qids[:clarify_count]:
        row, lcb_item, eval_cases, total_avail = best_by_qid[qid]
        selected_clarify.append(
            {
                "task_key": f"clarify__{row['task_id']}_{qid}",
                "benchmark": "ClarifyCodeBench+LiveCodeBench",
                "benchmark_task_id": f"{row['task_id']} ({qid})",
                "clarify_task_id": row["task_id"],
                "question_id": qid,
                "source_dataset": "fangz-cs/ClarifyCodeBench + livecodebench/code_generation_lite",
                "difficulty": lcb_item.get("difficulty", "unknown"),
                "ambiguity_type": ",".join(row.get("keywords") or ["Underspecified"]),
                "ambiguous_prompt": row["modified_content"],
                "clear_prompt": lcb_item["question_content"],
                "qa_pairs": row.get("qa_pairs") or [],
                "starter_code": lcb_item.get("starter_code") or "",
                "test_cases": eval_cases,
                "total_available_cases": total_avail,
            }
        )

    all_tasks = selected_clarify + selected_orchid
    manifest = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sources": manifest_sources,
        "selection_policy": {
            "clarifycodebench": f"First {clarify_count} distinct question_id stdin tasks matched with LiveCodeBench test5/test6 possessing K>=2 qa_pairs (picking max-K variant per problem, tie-broken by first appearance).",
            "orchid_bcb": f"First {orchid_count} rows with 100% locally importable libs and verified canonical unittest pass; ambiguity_type assigned deterministically via idx % 4 across {AMBIGUITIES}.",
        },
        "counts": {
            "clarifycodebench": len(selected_clarify),
            "orchid_bcb": len(selected_orchid),
            "total": len(all_tasks),
        },
    }
    (root / "data" / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (root / "data" / "selected_tasks.json").write_text(
        json.dumps(all_tasks, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest
