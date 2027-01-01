"""Portable prerequisites, source provenance, and bundled data (no Hub cache)."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def require_git():
    git = shutil.which("git")
    if not git:
        raise SystemExit("Git executable not found. Install Git and reopen your terminal before setup/running. A GitHub account or .git directory is not required.")
    check = subprocess.run([git, "--version"], capture_output=True, text=True)
    if check.returncode:
        raise SystemExit("Git is on PATH but cannot run. Repair your Git installation.")
    return git


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def resolve_recorded_path(value, root, run_dir=None):
    """Rebase an artifact reference, including legacy Windows paths, safely."""
    root = Path(root).resolve()
    text = str(value).replace("\\", "/")
    foreign_absolute = text.startswith("/") or (len(text)>1 and text[1]==":")
    if foreign_absolute:
        matches = [(text.rfind('/'+anchor+'/'), anchor) for anchor in ('runs','logs','config')]
        offset, _ = max(matches)
        if offset < 0:
            raise ValueError(f'Historical external path cannot be relocated: {value}')
        text = text[offset+1:]
    first = text.split('/')[0]
    base = root if first in ('runs','logs','config','scripts','docs') else Path(run_dir or root)
    candidate = (base / text).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError('Artifact path escapes the project directory.')
    return candidate


def project_reference(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()


def apply_retry_policy(root):
    policy = read_json(Path(root)/'config/retry-policy.json')
    for key in ('model_max_attempts','image_pull_max_attempts','environment_start_max_attempts'):
        if not isinstance(policy[key], int) or policy[key] < 1:
            raise ValueError(f'Invalid retry policy: {key}')
    os.environ['MSWEA_MODEL_RETRY_STOP_AFTER_ATTEMPT'] = str(policy['model_max_attempts'])
    return policy


def canonical_bytes(data):
    try:
        return data.decode("utf-8").replace("\r\n", "\n").encode("utf-8")
    except UnicodeDecodeError:
        return data


def verify_source(root, allow_modified=False):
    root = Path(root).resolve()
    manifest_path = root / "config/source-manifest.json"
    manifest = read_json(manifest_path)
    upstream = (root / "SOURCE_COMMIT.txt").read_text(encoding="utf-8-sig").strip()
    if upstream != manifest["upstream_commit"]:
        raise SystemExit("SOURCE_COMMIT.txt does not match the bundled source manifest.")
    source = root / "mini-swe-agent"
    modifications = {}
    for relative, expected in manifest["files"].items():
        path = (source / relative).resolve()
        if not path.is_relative_to(source.resolve()) or not path.is_file():
            if not allow_modified:
                raise SystemExit(f"Missing/invalid baseline source file: {relative}")
            modifications[relative] = None
            continue
        if hashlib.sha256(canonical_bytes(path.read_bytes())).hexdigest() != expected:
            if not allow_modified:
                raise SystemExit(f"Baseline source was modified: {relative}. Use a separate component runner for experiments, or explicitly pass --allow-modified-source to Prepare-Baseline.py.")
            modifications[relative] = hashlib.sha256(canonical_bytes(path.read_bytes())).hexdigest()
    expected_python = {name for name in manifest["files"] if name.startswith("src/minisweagent/") and name.endswith(".py")}
    actual_python = {p.relative_to(source).as_posix() for p in (source / "src/minisweagent").rglob("*.py")}
    if actual_python != expected_python:
        if not allow_modified:
            raise SystemExit("Baseline source contains added/removed Python modules. Use a separate component runner.")
        for name in actual_python - expected_python:
            modifications[name] = hashlib.sha256(canonical_bytes((source/name).read_bytes())).hexdigest()
    git = require_git()
    revision = subprocess.run([git, "-C", str(source), "rev-parse", "HEAD"], capture_output=True, text=True)
    return {"upstream_commit": upstream, "verified_files": len(manifest["files"]),
            "source_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "working_git_commit": revision.stdout.strip() if revision.returncode == 0 else None,
            "source_dirty": bool(modifications), "modified_files_sha256": modifications,
            "allow_modified_source": allow_modified}


def load_frozen_data(root, snapshot_dir=None):
    root = Path(root).resolve()
    if snapshot_dir is None:
        index = read_json(root / "config/handoff-data.json")
        snapshot = (root / index["snapshot_dir"]).resolve()
    else:
        snapshot = Path(snapshot_dir).resolve()
    manifest = read_json(snapshot / "run-manifest.json")
    paths = [snapshot / "dataset/test.jsonl", snapshot / "evaluation-dataset.json"]
    for path in paths:
        relative = path.relative_to(snapshot).as_posix()
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["sha256"][relative]:
            raise SystemExit(f"Bundled dataset checksum failed: {relative}")
    rows = [json.loads(line) for line in paths[0].read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    evaluation = read_json(paths[1])
    ids = [row["instance_id"] for row in rows]
    if len(ids) != 300 or len(set(ids)) != 300 or ids != manifest["instance_ids"]:
        raise SystemExit("Expected the original ordered 300-instance Lite snapshot.")
    if {row["instance_id"] for row in evaluation} != set(ids):
        raise SystemExit("Generation and evaluation snapshots do not contain the same instances.")
    return rows, evaluation, manifest, snapshot
