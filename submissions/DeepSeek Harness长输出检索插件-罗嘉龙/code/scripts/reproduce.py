"""Restore deduplicated sanitized exports and rescore without model/API requests."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

GROUP = Path(__file__).resolve().parents[2]


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def contained(base, relative):
    path = (base / relative).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError("Archive path escapes its base")
    return path


def run(phase):
    info = load(GROUP / "artifacts" / phase / "ARCHIVE-MAP.json")
    work = GROUP / ".work"
    work.mkdir(exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix=phase + "-", dir=work))
    for original, entry in info["members"].items():
        source = contained(GROUP, entry["path"])
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError("Submission content changed: " + entry["path"])
        dest = contained(target, original)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    for name, digest in load(target / "EXPORT-SHA256.json").items():
        if hashlib.sha256(contained(target, name).read_bytes()).hexdigest() != digest:
            raise ValueError("Original export digest mismatch: " + name)
    for path in target.rglob("*.ndjson.gz"):
        path.with_suffix("").write_bytes(gzip.decompress(path.read_bytes()))
    expected_scores = load(target / "scores.json")
    expected_summary = load(target / "summary.json")
    analyze = target / "documentation" / "phase3" / "analyze.py"
    result = subprocess.run([sys.executable, str(analyze), str(target)], capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    scores = load(target / "scores.json")
    summary = load(target / "summary.json")
    if scores != expected_scores:
        raise ValueError("Recomputed per-session scores differ")
    for field in ["config", "arm_summaries", "paired", "task_family_means"]:
        if summary[field] != expected_summary[field]:
            raise ValueError("Recomputed summary differs: " + field)
    print(json.dumps({"phase": phase, "archive_members_verified": len(info["members"]),
        "sessions": len(scores), "all_scores_identical": True, "all_primary_statistics_identical": True,
        "work_directory": str(target.relative_to(GROUP))}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["phase3", "phase4", "phase5", "phase6"], default="phase6")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    for phase in (["phase3", "phase4", "phase5", "phase6"] if args.all else [args.phase]):
        run(phase)


if __name__ == "__main__":
    main()
