"""Resumeable 300-instance Lite run for the experience-only agent.

Batch size is chosen from host D: free space and estimated image size.
Each missing image is charged at its full size plus VHDX overhead. A pull
starts only when that charge cannot leave D: with less than 5 GiB free.
Space already inside the VHDX does not reduce D:. Deleting images inside
WSL does not shrink the VHDX. The next batch is not prefetched.
Missing trajectories abort instead of evaluating empty patches.
Generation uses scripts/Component-Agent.py. Baseline source is not modified.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback
from handoff_support import require_git, verify_source, load_frozen_data, apply_retry_policy, resolve_recorded_path, project_reference
from attempt_logging import event

require_git()

import docker
from minisweagent.config import get_config_from_spec
from minisweagent.run.benchmarks.swebench import get_swebench_docker_image_name
from minisweagent.utils.serialize import recursive_merge

ROOT = Path(__file__).resolve().parents[1]
POLICY = apply_retry_policy(ROOT)
os.chdir(ROOT)
parser = argparse.ArgumentParser()
parser.add_argument("--seed-run", type=Path)
parser.add_argument("--run-dir", type=Path, required=True)
parser.add_argument("--workers", type=int, default=3)
parser.add_argument("--eval-workers", type=int, default=2)
parser.add_argument("--snapshot-dir", type=Path)
parser.add_argument("--ids-file", type=Path, help="JSON list of instance_ids; run only these")
parser.add_argument("--fresh", action="store_true", help="Do not reuse seed trajectories")
parser.add_argument("--check-only", action="store_true", help="Validate local inputs without Docker/model calls")
parser.add_argument("--paired-run-dir", type=Path, help="Second independent run of instances 81-300. Each image is pulled once, both runs are graded, then the image is deleted.")
args = parser.parse_args()
if args.seed_run is None and not args.fresh:
    parser.error("--seed-run is required unless --fresh is set")
RUN = args.run_dir.resolve()
SEED = args.seed_run.resolve() if args.seed_run else None
PAIRED = args.paired_run_dir.resolve() if args.paired_run_dir else None
if PAIRED is None:
    default_paired = RUN.parent / (RUN.name + "-pass2")
    if (default_paired / "run-manifest.json").is_file():
        PAIRED = default_paired.resolve()
TAIL_IDS = []
RUN.mkdir(parents=True, exist_ok=True)
CLIENT = None
PYTHON = sys.executable
AGENT_ENTRY = ROOT / "scripts" / "Component-Agent.py"
HOST_DISK = Path(os.environ.get("EXPERIENCE_HOST_DISK", "/mnt/d"))
HOST_MIN_FREE_BYTES = int(float(os.environ.get("EXPERIENCE_HOST_MIN_FREE_GB", "5")) * 1024**3)
GUEST_WORKING_RESERVE = int(float(os.environ.get("EXPERIENCE_GUEST_RESERVE_GB", "3")) * 1024**3)
# Upper bound on how much a pull can grow the VHDX beyond the final image size.
VHD_GROWTH_OVERHEAD = 1.2
MAX_DYNAMIC_BATCH = 10
IMAGE_BYTES = {
    "matplotlib": 11 * 1024**3,
    "django": int(2.5 * 1024**3),
    "astropy": 3 * 1024**3,
    "sympy": 3 * 1024**3,
    "sphinx": 3 * 1024**3,
    "pytest": 2 * 1024**3,
    "pylint": 2 * 1024**3,
    "scikit-learn": 4 * 1024**3,
    "seaborn": 5 * 1024**3,
    "xarray": 3 * 1024**3,
    "requests": 2 * 1024**3,
    "pydicom": int(2.5 * 1024**3),
}

def now():
    return datetime.now(timezone.utc).isoformat()

def write_json(path, data):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8", newline="\n")
    temp.replace(path)

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def same_agent_config(left, right):
    return left == right

def command(command, log, timeout_override=None, operation='command', attempt=1, max_attempts=1, target=None):
    if log.exists():
        backup=log.with_name(log.stem+"-previous-"+datetime.now().strftime("%Y%m%d-%H%M%S")+log.suffix)
        shutil.copy2(log,backup)
    with log.open("w", encoding="utf-8") as stream:
        timeout = POLICY['image_pull_timeout_seconds'] if len(command)>1 and command[0]=="docker" and command[1]=="pull" else None
        if timeout_override is not None:
            timeout=timeout_override
        try:
            log_rel = log.relative_to(RUN).as_posix()
        except ValueError:
            log_rel = log.as_posix()
        fields={'operation':operation,'attempt':attempt,'max_attempts':max_attempts,'retry_number':attempt-1,
                'target':target,'timeout_seconds':timeout,'log_path':log_rel}
        event(RUN/'operation-attempts.jsonl',**fields,status='started')
        try:
            result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout)
        except BaseException as exc:
            event(RUN/'operation-attempts.jsonl',**fields,status='failed',exception_type=type(exc).__name__)
            raise
        event(RUN/'operation-attempts.jsonl',**fields,status='succeeded' if result.returncode==0 else 'failed',returncode=result.returncode)
    if result.returncode:
        raise RuntimeError(f"Command exit {result.returncode}; see {log.relative_to(RUN)}")

def official_summary(seed_dir):
    for path in sorted(seed_dir.glob("*.json")):
        value = read_json(path)
        if isinstance(value, dict) and value.get("schema_version") == 2 and "resolved_ids" in value:
            return path, value
    raise SystemExit(f"No official evaluation summary in {seed_dir}")

def build_seed_results(seed_dir, config, snapshot_manifest, source_commit, first_ids):
    if (seed_dir / "effective-config.json").is_file():
        if not same_agent_config(read_json(seed_dir / "effective-config.json"), config):
            raise SystemExit("Seed effective-config.json does not match the 100-step experience run config.")
    else:
        write_json(seed_dir / "effective-config.json", config)
    summary_path, summary = official_summary(seed_dir)
    gen = read_json(seed_dir / "generation-summary.json")
    rows_by_id = {row["instance_id"]: row for row in gen["instances"]}
    if [row["instance_id"] for row in gen["instances"]] != first_ids:
        raise SystemExit("Seed generation-summary.json is not the first 10 Lite instances in original order.")
    instances = []
    for iid in first_ids:
        row = dict(rows_by_id[iid])
        report = seed_dir / "official-reports" / iid / "report.json"
        if not report.is_file():
            matches = list((ROOT / "logs" / "run_evaluation").glob(seed_dir.name + "-lf-*/*/" + iid + "/report.json"))
            if matches:
                report = max(matches, key=lambda path: path.stat().st_mtime)
                shutil.copytree(report.parent, seed_dir / "official-reports" / iid, dirs_exist_ok=True)
                report = seed_dir / "official-reports" / iid / "report.json"
        row["resolved"] = iid in summary.get("resolved_ids", [])
        row["evaluation_error"] = iid in summary.get("error_ids", [])
        row["empty_patch"] = iid in summary.get("empty_patch_ids", [])
        row["infrastructure_failure"] = iid in summary.get("infra_failure_ids", [])
        row["official_instance_report"] = report.relative_to(ROOT).as_posix() if report.is_file() else None
        instances.append(row)
    result = {
        "run_name": seed_dir.name,
        "component": "experience-only",
        "manifest": {
            "instance_ids": first_ids,
            "source_commit": source_commit,
            "dataset_fingerprint": snapshot_manifest["dataset_fingerprint"],
            "evaluation_fingerprint": snapshot_manifest["evaluation_fingerprint"],
        },
        "official_summary": summary,
        "official_summary_file": summary_path.name,
        "instances": instances,
    }
    write_json(seed_dir / "experience-seed-results.json", result)
    return result

def generation_stats(iid, run=None):
    run = RUN if run is None else run
    path = run / iid / (iid + ".traj.json")
    if not path.exists():
        return {"instance_id": iid, "exit_status": "EnvironmentStartFailure", "api_calls": 0,
                "estimated_cost_usd": 0, "prompt_tokens": 0, "completion_tokens": 0,
                "returned_models": [], "trajectory_path": None}
    data = read_json(path)
    info = data["info"]
    c = info["config"]
    assert c["agent"]["step_limit"] == 100 and c["agent"]["cost_limit"] == 0.5
    assert c["model"]["model_name"] == "openai/deepseek-v4-flash"
    responses = [m.get("extra", {}).get("response", {}) for m in data.get("messages", [])]
    responses = [r for r in responses if isinstance(r, dict)]
    usage = [r["usage"] for r in responses if isinstance(r.get("usage"), dict)]
    return {"instance_id": iid, "exit_status": info["exit_status"],
            "api_calls": info["model_stats"]["api_calls"],
            "estimated_cost_usd": info["model_stats"]["instance_cost"],
            "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usage),
            "completion_tokens": sum(u.get("completion_tokens", 0) for u in usage),
            "returned_models": sorted({r["model"] for r in responses if r.get("model")}),
            "trajectory_path": path.relative_to(run).as_posix()}

def publish(stage, batch=None, error=None, extra=None):
    stats = [generation_stats(i) for i in IDS if (RUN/i/(i+".traj.json")).exists()]
    grades = read_json(RUN/"grades.json") if (RUN/"grades.json").exists() else {}
    state = {"updated_at_utc": now(), "stage": stage, "batch": batch, "component": "experience-only",
             "selected": len(IDS), "generated": len(stats), "graded": len(grades),
             "resolved": sum(g.get("resolved", False) for g in grades.values()),
             "estimated_cost_usd": round(sum(s["estimated_cost_usd"] for s in stats), 6),
             "api_calls": sum(s["api_calls"] for s in stats), "error": error}
    try:
        state.update(disk_snapshot())
    except Exception:
        pass
    if extra:
        state.update(extra)
    write_json(RUN/"status.json", state)
    print(json.dumps(state), flush=True)
    return stats, grades

def stop_generation_containers(log):
    names = set(re.findall(r"--name (minisweagent-[a-f0-9]+)", log.read_text(encoding="utf-8", errors="replace")))
    for name in names:
        try:
            CLIENT.containers.get(name).stop(timeout=2)
        except docker.errors.NotFound:
            pass

def remove_eval_containers(instance_ids):
    removed = []
    markers = [f"sweb.eval.{iid}." for iid in instance_ids]
    for container in CLIENT.containers.list(all=True):
        name = container.name or ""
        if any(marker in name for marker in markers):
            try:
                container.remove(force=True)
                removed.append(name)
            except docker.errors.APIError:
                pass
    return removed

def cleanup_images(rows):
    remove_eval_containers([row["instance_id"] for row in rows])
    removed = []
    for row in rows:
        name = get_swebench_docker_image_name(row)
        try:
            CLIENT.images.remove(name, force=True, noprune=False)
            removed.append(name)
        except docker.errors.NotFound:
            pass
        except docker.errors.APIError as exc:
            removed.append({"image": name, "cleanup_error": str(exc)})
    try:
        CLIENT.images.prune()
    except docker.errors.APIError:
        pass
    return removed

def repo_key(iid):
    rest = iid.split("__", 1)[-1]
    return re.sub(r"-\d+$", "", rest).lower()

def find_vhdx():
    env = os.environ.get("EXPERIENCE_VHDX")
    if env:
        path = Path(env)
        if path.is_file():
            return path
    roots = [HOST_DISK / "WSL", HOST_DISK]
    for root in roots:
        if not root.is_dir():
            continue
        direct = root / "Ubuntu" / "ext4.vhdx"
        if direct.is_file():
            return direct
        try:
            matches = list(root.glob("*/ext4.vhdx"))
        except OSError:
            matches = []
        if matches:
            return max(matches, key=lambda p: p.stat().st_size)
    return None

def image_local(row):
    if CLIENT is None:
        return False
    try:
        CLIENT.images.get(get_swebench_docker_image_name(row))
        return True
    except docker.errors.NotFound:
        return False
    except Exception:
        return False

def local_swebench_repos():
    found = set()
    if CLIENT is None:
        return found
    try:
        images = CLIENT.images.list()
    except Exception:
        return found
    for image in images:
        for tag in image.tags or []:
            if "_1776_" not in tag:
                continue
            rest = tag.split("_1776_", 1)[-1].split(":")[0]
            found.add(re.sub(r"-\d+$", "", rest).lower())
    return found

def estimate_pull_bytes(row, known_repos):
    if image_local(row):
        return 0
    # Same-repo images often share layers, but that discount is not an upper
    # bound. Charge the full image so a pull cannot cross the D: floor.
    del known_repos
    key = repo_key(row["instance_id"])
    return IMAGE_BYTES.get(key, 5 * 1024**3)

def pull_charge_bytes(est):
    if est <= 0:
        return 0
    return int(est * VHD_GROWTH_OVERHEAD)

def disk_snapshot():
    host_free = shutil.disk_usage(HOST_DISK).free if HOST_DISK.exists() else 0
    guest = shutil.disk_usage("/")
    vhdx = find_vhdx()
    vhd_bytes = vhdx.stat().st_size if vhdx and vhdx.is_file() else 0
    slack = max(0, vhd_bytes - guest.used) if vhd_bytes else 0
    grow_allowed = host_free >= HOST_MIN_FREE_BYTES
    grow = max(0, host_free - HOST_MIN_FREE_BYTES) if grow_allowed else 0
    budget = slack + grow - GUEST_WORKING_RESERVE
    budget = max(0, budget)
    return {
        "host_disk": HOST_DISK.as_posix(),
        "host_free_bytes": host_free,
        "host_d_free_gb": round(host_free / 1024**3, 2),
        "host_min_free_gb": round(HOST_MIN_FREE_BYTES / 1024**3, 2),
        "vhdx": vhdx.as_posix() if vhdx else None,
        "vhdx_gb": round(vhd_bytes / 1024**3, 2),
        "guest_used_gb": round(guest.used / 1024**3, 2),
        "vhd_slack_bytes": slack,
        "vhd_slack_gb": round(slack / 1024**3, 2),
        "grow_allowed": grow_allowed,
        "write_budget_bytes": budget,
        "write_budget_gb": round(budget / 1024**3, 2),
    }

def pull_keeps_host_floor(est, snap):
    """True when charging `est` cannot leave D: with less than 5 GiB free."""
    need = pull_charge_bytes(est)
    if need <= 0:
        return True
    slack = int(snap["vhd_slack_bytes"])
    host_free = int(snap["host_free_bytes"])
    growth = max(0, need - slack)
    return host_free - growth >= HOST_MIN_FREE_BYTES

def consume_disk(snap, est):
    """Project the snapshot after a pull that was charged at `est`."""
    need = pull_charge_bytes(est)
    slack = int(snap["vhd_slack_bytes"])
    host_free = int(snap["host_free_bytes"])
    growth = max(0, need - slack)
    host_free -= growth
    slack = max(0, slack - need)
    grow = max(0, host_free - HOST_MIN_FREE_BYTES) if host_free >= HOST_MIN_FREE_BYTES else 0
    budget = max(0, slack + grow - GUEST_WORKING_RESERVE)
    projected = dict(snap)
    projected.update({
        "host_free_bytes": host_free,
        "host_d_free_gb": round(host_free / 1024**3, 2),
        "vhd_slack_bytes": slack,
        "vhd_slack_gb": round(slack / 1024**3, 2),
        "grow_allowed": host_free >= HOST_MIN_FREE_BYTES,
        "write_budget_bytes": budget,
        "write_budget_gb": round(budget / 1024**3, 2),
    })
    return projected, budget

def write_budget_bytes():
    snap = disk_snapshot()
    return int(snap["write_budget_bytes"]), snap

def next_batch_id():
    nums = []
    batches = RUN / "batches"
    if batches.is_dir():
        for path in batches.glob("batch-*"):
            try:
                nums.append(int(path.name.split("-")[1]))
            except (IndexError, ValueError):
                pass
    return f"batch-{max(nums, default=0) + 1:03d}"

def plan_batch(candidates):
    known = local_swebench_repos()
    taken = []
    budget, snap = write_budget_bytes()
    working = snap
    pool = budget
    for row in candidates:
        if len(taken) >= MAX_DYNAMIC_BATCH:
            break
        est = estimate_pull_bytes(row, known)
        need = pull_charge_bytes(est)
        if need > 0 and (need > pool or not pull_keeps_host_floor(est, working)):
            break
        taken.append(row)
        working, pool = consume_disk(working, est)
        known.add(repo_key(row["instance_id"]))
    return taken, snap

def pull_one(batch, row):
    name = get_swebench_docker_image_name(row)
    try:
        CLIENT.images.get(name)
        print("image local, skip pull " + row["instance_id"], flush=True)
        return
    except docker.errors.NotFound:
        pass
    print("docker pull " + row["instance_id"], flush=True)
    for attempt in range(POLICY["image_pull_max_attempts"]):
        try:
            command(
                ["docker", "pull", name],
                batch / (row["instance_id"] + "-pull.log"),
                timeout_override=POLICY["image_pull_timeout_seconds"],
                operation="image_pull",
                attempt=attempt + 1,
                max_attempts=POLICY["image_pull_max_attempts"],
                target=row["instance_id"],
            )
            break
        except (subprocess.TimeoutExpired, RuntimeError):
            if attempt + 1 == POLICY["image_pull_max_attempts"]:
                raise
    try:
        CLIENT.images.get(name)
    except docker.errors.NotFound:
        raise RuntimeError("Prefetch finished but image still missing: " + row["instance_id"])

def prefetch_rows(batch, rows):
    pulled = []
    known = local_swebench_repos()
    for row in rows:
        est = estimate_pull_bytes(row, known)
        budget, snap = write_budget_bytes()
        need = pull_charge_bytes(est)
        if need > 0 and (need > budget or not pull_keeps_host_floor(est, snap)):
            if not pulled:
                raise RuntimeError(
                    "Pull would leave D: under "
                    + f"{snap['host_min_free_gb']}GiB: "
                    + row["instance_id"]
                    + f" (image ~{est / 1024**3:.1f}GiB, charged {need / 1024**3:.1f}GiB, "
                    + f"budget {snap['write_budget_gb']}GiB, "
                    + f"D_free {snap['host_d_free_gb']}GiB, slack {snap['vhd_slack_gb']}GiB, "
                    + f"grow_allowed={snap['grow_allowed']})"
                )
            break
        pull_one(batch, row)
        after = disk_snapshot()
        if need > 0 and after["host_free_bytes"] < HOST_MIN_FREE_BYTES:
            raise RuntimeError(
                "D: free fell below "
                + f"{after['host_min_free_gb']}GiB after pulling "
                + row["instance_id"]
                + f" (D_free {after['host_d_free_gb']}GiB). Not pulling another image."
            )
        pulled.append(row)
        known.add(repo_key(row["instance_id"]))
    write_json(
        batch / "prefetch-completed.json",
        {"completed_at_utc": now(), "instance_ids": [r["instance_id"] for r in pulled], "disk": disk_snapshot()},
    )
    return pulled

if not AGENT_ENTRY.is_file():
    raise SystemExit("Missing scripts/Component-Agent.py")

dataset, evaluation, snapshot_manifest, snapshot = load_frozen_data(ROOT, args.snapshot_dir)
ROWS = dataset
IDS = [r["instance_id"] for r in ROWS]
if args.ids_file:
    wanted = json.loads(args.ids_file.read_text(encoding="utf-8-sig"))
    if isinstance(wanted, dict):
        wanted = wanted.get("instance_ids") or [row["instance_id"] for row in wanted.get("instances") or []]
    by_id = {row["instance_id"]: row for row in dataset}
    missing = [iid for iid in wanted if iid not in by_id]
    if missing:
        raise SystemExit("Unknown instance_ids: " + ",".join(missing[:12]))
    IDS = list(wanted)
    ROWS = [by_id[iid] for iid in IDS]
elif len(IDS) != 300:
    raise SystemExit("Expected 300 Lite instances unless --ids-file is set")
assert len(IDS) == len(set(IDS))
EVAL = {r["instance_id"]: r for r in evaluation}
source_identity = verify_source(ROOT)
commit = source_identity["upstream_commit"]
config = recursive_merge(get_config_from_spec("benchmarks/swebench.yaml"), get_config_from_spec("config/deepseek.yaml"), {"agent": {"step_limit":100,"cost_limit":0.5}})
reuse_seed = bool(SEED) and not args.fresh
if reuse_seed:
    if (SEED / "baseline-results.json").is_file():
        seed = read_json(SEED / "baseline-results.json")
    else:
        seed = build_seed_results(SEED, config, snapshot_manifest, commit, IDS[:10])
    assert seed["manifest"]["instance_ids"] == IDS[:10]
    assert seed["manifest"]["source_commit"] == commit
    assert same_agent_config(read_json(SEED/"effective-config.json"), config)
    assert seed["manifest"]["dataset_fingerprint"] == snapshot_manifest["dataset_fingerprint"]
    assert seed["manifest"]["evaluation_fingerprint"] == snapshot_manifest["evaluation_fingerprint"]
else:
    seed = None

def grade_map(run):
    path = run / "grades.json"
    return read_json(path) if path.is_file() else {}

def paired_tail_ids():
    if not PAIRED:
        return []
    manifest_path = PAIRED / "run-manifest.json"
    if manifest_path.is_file():
        return read_json(manifest_path)["instance_ids"]
    graded = grade_map(RUN)
    return [iid for iid in IDS if iid not in graded]

def ensure_paired_run():
    global TAIL_IDS
    if not PAIRED:
        TAIL_IDS = []
        return
    if len(IDS) != 300:
        raise SystemExit("--paired-run-dir requires the 300-instance run")
    if not (RUN / "run-manifest.json").is_file():
        raise SystemExit("--paired-run-dir requires an existing primary run")
    expected = IDS[80:]
    manifest_path = PAIRED / "run-manifest.json"
    if manifest_path.is_file():
        TAIL_IDS = read_json(manifest_path)["instance_ids"]
        if TAIL_IDS != expected:
            raise SystemExit("Paired run instance_ids are not instances 81-300")
        for rel, expected_sha in read_json(manifest_path)["sha256"].items():
            assert sha(PAIRED / rel) == expected_sha
        return
    graded = grade_map(RUN)
    tail = [iid for iid in IDS if iid not in graded]
    if tail != expected:
        raise SystemExit("Ungraded instances are not 81-300; refusing to start the paired run")
    TAIL_IDS = tail
    rows = [row for row in ROWS if row["instance_id"] in set(TAIL_IDS)]
    PAIRED.mkdir(parents=True, exist_ok=True)
    (PAIRED / "dataset").mkdir(parents=True, exist_ok=True)
    (PAIRED / "dataset" / "test.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8", newline="\n")
    write_json(PAIRED / "evaluation-dataset.json", [EVAL[iid] for iid in TAIL_IDS])
    write_json(PAIRED / "effective-config.json", config)
    write_json(PAIRED / "preds.json", {})
    write_json(PAIRED / "grades.json", {})
    paired_manifest = {
        "created_at_utc": now(), "dataset": "princeton-nlp/SWE-Bench_Lite", "split": "test",
        "component": "experience-only", "agent_entry": "scripts/Component-Agent.py",
        "dataset_fingerprint": snapshot_manifest["dataset_fingerprint"],
        "evaluation_dataset": "SWE-bench/SWE-bench_Lite",
        "evaluation_fingerprint": snapshot_manifest["evaluation_fingerprint"],
        "instance_ids": TAIL_IDS, "source_commit": commit,
        "source_verification": source_identity, "data_loading": "bundled-json-snapshot",
        "snapshot_source": project_reference(snapshot, ROOT),
        "paired_primary": project_reference(RUN, ROOT), "retry_policy": POLICY,
        "reused_ids": [], "generation_workers_new": args.workers,
        "evaluation_workers_new": args.eval_workers,
        "image_policy": "pull once, grade both independent runs, then delete",
        "sha256": {p.relative_to(PAIRED).as_posix(): sha(p) for p in [
            PAIRED / "dataset/test.jsonl", PAIRED / "evaluation-dataset.json", PAIRED / "effective-config.json"]},
    }
    write_json(manifest_path, paired_manifest)

def remaining_rows():
    graded = grade_map(RUN)
    if not PAIRED:
        return [row for row in ROWS if row["instance_id"] not in graded]
    paired = grade_map(PAIRED)
    tail = set(TAIL_IDS)
    return [row for row in ROWS if row["instance_id"] in tail and (row["instance_id"] not in graded or row["instance_id"] not in paired)]

def write_run_status(run, expected_ids, stage, batch=None, error=None):
    stats = [generation_stats(iid, run) for iid in expected_ids if (run / iid / (iid + ".traj.json")).exists()]
    grades = grade_map(run)
    state = {"updated_at_utc": now(), "stage": stage, "batch": batch, "component": "experience-only",
             "selected": len(expected_ids), "generated": len(stats), "graded": len(grades),
             "resolved": sum(bool(row.get("resolved")) for row in grades.values()),
             "estimated_cost_usd": round(sum(row["estimated_cost_usd"] for row in stats), 6),
             "api_calls": sum(row["api_calls"] for row in stats), "error": error}
    try:
        state.update(disk_snapshot())
    except Exception:
        pass
    write_json(run / "status.json", state)

def run_batch_pass(run, rows, batch, batch_id):
    grades = grade_map(run)
    pending = [row for row in rows if row["instance_id"] not in grades]
    if not pending:
        return 0
    ids = [row["instance_id"] for row in pending]
    batch.mkdir(parents=True, exist_ok=True)
    (batch / "dataset").mkdir(exist_ok=True)
    (batch / "dataset" / "test.jsonl").write_text("\n".join(json.dumps(row) for row in pending) + "\n", encoding="utf-8", newline="\n")
    write_json(batch / "evaluation-dataset.json", [EVAL[iid] for iid in ids])
    workers = max(1, min(args.workers, len(ids)))
    eval_workers = max(1, min(args.eval_workers, len(ids)))
    role = "primary" if run == RUN else "paired"
    publish("generation", batch_id, extra={"batch_size": len(ids), "pass_run": run.name, "pass_role": role})
    cmd = [PYTHON, str(AGENT_ENTRY), "--attempt-log", str(run / "model-attempts.jsonl"),
           "--subset", str(batch / "dataset"), "--split", "test", "--workers", str(workers),
           "--config", "benchmarks/swebench.yaml", "--config", "config/deepseek.yaml",
           "--config", "agent.step_limit=100", "--config", "agent.cost_limit=0.5", "--output", str(run)]
    command(cmd, batch / "generation-console.log", operation="generation_batch", target=run.name + ":" + batch_id)
    stop_generation_containers(batch / "generation-console.log")
    missing = []
    for iid in ids:
        stats = generation_stats(iid, run)
        if stats["exit_status"] in {"AuthenticationError", "PermissionDeniedError"}:
            raise RuntimeError("Model authentication/quota error; check provider account before resuming.")
        if not stats.get("trajectory_path") or stats["exit_status"] in {
            "EnvironmentStartFailure", "CalledProcessError", "InternalServerError", "APIError", "APIConnectionError"
        }:
            missing.append(iid + ":" + (stats.get("exit_status") or "no-traj"))
    if missing:
        raise RuntimeError("Generation produced no trajectory; refusing empty-patch eval: " + ", ".join(missing))
    preds = read_json(run / "preds.json")
    absent = [iid for iid in ids if iid not in preds]
    if absent:
        raise RuntimeError("Predictions missing after generation: " + ", ".join(absent))
    write_json(batch / "preds.json", {iid: preds[iid] for iid in ids})
    images = []
    for row in pending:
        name = get_swebench_docker_image_name(row)
        try:
            image = CLIENT.images.get(name)
            images.append({"instance_id": row["instance_id"], "image_name": name, "image_id": image.id,
                           "repo_digests": image.attrs.get("RepoDigests", [])})
        except docker.errors.NotFound:
            images.append({"instance_id": row["instance_id"], "image_name": name, "unavailable": True})
    write_json(batch / "container-images.json", images)
    unavailable = [item["instance_id"] for item in images if item.get("unavailable")]
    if unavailable:
        raise RuntimeError("Images missing after generation; refusing eval: " + ", ".join(unavailable))
    run_id = run.name + "-" + batch_id + "-eval"
    publish("evaluation", batch_id, extra={"pass_run": run.name, "pass_role": role})
    command([PYTHON, str(ROOT / "scripts/Evaluate-Run.py"), str(batch), "--timeout", "1800",
             "--workers", str(eval_workers), "--run-id", run_id], batch / "evaluation-console.log")
    official = [(path, read_json(path)) for path in batch.glob("*.json")]
    summaries = [(path, data) for path, data in official if isinstance(data, dict) and data.get("schema_version") == 2 and "resolved_ids" in data]
    if len(summaries) != 1:
        raise RuntimeError("Expected exactly one official summary for " + run.name + " " + batch_id)
    summary_path, summary = summaries[0]
    assert set(summary["submitted_ids"]) == set(ids)
    grades = grade_map(run)
    for iid in ids:
        reports = list((ROOT / "logs" / "run_evaluation" / run_id).glob("*/" + iid + "/report.json"))
        detail = {}
        evidence_dir = None
        if reports:
            detail = read_json(reports[0])[iid]
            shutil.copytree(reports[0].parent, run / "official-reports" / iid, dirs_exist_ok=True)
            evidence_dir = "official-reports/" + iid
        grades[iid] = {**generation_stats(iid, run), "resolved": iid in summary["resolved_ids"],
                       "evaluation_error": iid in summary.get("error_ids", []),
                       "infrastructure_failure": iid in summary.get("infra_failure_ids", []),
                       "empty_patch": iid in summary.get("empty_patch_ids", []), "official_details": detail,
                       "official_summary": summary_path.relative_to(run).as_posix(),
                       "official_evidence_dir": evidence_dir}
    write_json(run / "grades.json", grades)
    if run != RUN:
        write_run_status(run, TAIL_IDS, "batch_completed", batch_id)
    return len(ids)

if args.check_only:
    tail = paired_tail_ids()
    if PAIRED and tail != IDS[80:]:
        raise SystemExit("Paired tail is not instances 81-300")
    print(json.dumps({"ok":True,"component":"experience-only","instances":len(IDS),"source":source_identity,
                      "data_loading":"bundled-json-snapshot","seed_instances":len(seed["instances"]) if seed else 0,
                      "agent_entry":AGENT_ENTRY.name,"disk":disk_snapshot(),
                      "batch_size":"dynamic-host-disk","host_min_free_gb":HOST_MIN_FREE_BYTES/1024**3,
                      "paired_run": None if not PAIRED else {"dir": PAIRED.name, "instances": len(tail)},
                      "image_policy": "pull once for both passes" if PAIRED else "pull once per batch"},indent=2))
    raise SystemExit(0)
CLIENT = docker.from_env(timeout=1800)

if not (RUN/"run-manifest.json").exists():
    (RUN/"dataset").mkdir()
    p = RUN/"dataset/test.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in ROWS)+"\n", encoding="utf-8", newline="\n")
    write_json(RUN/"evaluation-dataset.json", [EVAL[i] for i in IDS])
    write_json(RUN/"effective-config.json", config)
    protected = [image.id for image in CLIENT.images.list()]
    manifest = {"created_at_utc":now(), "dataset":"princeton-nlp/SWE-Bench_Lite", "split":"test",
                "component":"experience-only","agent_entry":"scripts/Component-Agent.py",
                "dataset_fingerprint":snapshot_manifest["dataset_fingerprint"], "evaluation_dataset":"SWE-bench/SWE-bench_Lite",
                "evaluation_fingerprint":snapshot_manifest["evaluation_fingerprint"],"instance_ids":IDS,"source_commit":commit,
                "source_verification":source_identity,"data_loading":"bundled-json-snapshot","snapshot_source":project_reference(snapshot,ROOT),
                "seed_run":project_reference(SEED,ROOT) if SEED else None,"retry_policy":POLICY,
                "reused_ids":IDS[:10] if reuse_seed else [],"generation_workers_new":args.workers,
                "generation_workers_reused":1 if reuse_seed else 0,"evaluation_workers_new":args.eval_workers,
                "batch_size":"dynamic-host-disk","host_disk":HOST_DISK.as_posix(),
                "host_min_free_gb":HOST_MIN_FREE_BYTES/1024**3,"max_dynamic_batch":MAX_DYNAMIC_BATCH,
                "protected_initial_images":protected,
                "versions":{n:importlib.metadata.version(n) for n in ["mini-swe-agent","litellm","mcp","swebench","datasets"]},
                "sha256":{p.relative_to(RUN).as_posix():sha(p) for p in [RUN/"dataset/test.jsonl",RUN/"evaluation-dataset.json",RUN/"effective-config.json"]}}
    write_json(RUN/"run-manifest.json", manifest)
    grades = {}
    if reuse_seed:
        for row in seed["instances"]:
            iid = row["instance_id"]
            shutil.copytree(SEED/iid,RUN/iid,dirs_exist_ok=True)
            evidence = SEED/"official-reports"/iid/"report.json"
            if not evidence.exists() and row.get("official_instance_report"):
                evidence = resolve_recorded_path(row["official_instance_report"], ROOT, SEED)
            if evidence.exists():
                shutil.copytree(evidence.parent, RUN/"official-reports"/iid, dirs_exist_ok=True)
                evidence_dir = "official-reports/" + iid
            else:
                evidence_dir = None
            grades[iid] = {**row, **generation_stats(iid), "reused_from": project_reference(SEED, ROOT),
                           "official_evidence_dir": evidence_dir}
        write_json(RUN/"preds.json",read_json(SEED/"preds.json"))
    else:
        write_json(RUN/"preds.json", {})
    write_json(RUN/"grades.json",grades)
manifest=read_json(RUN/"run-manifest.json")
for rel, expected in manifest["sha256"].items():
    assert sha(RUN/rel)==expected

try:
    ensure_paired_run()
    if reuse_seed and not (RUN/"seed-image-cleanup.json").exists():
        write_json(RUN/"seed-image-cleanup.json",{"completed_at_utc":now(),"instance_ids":IDS[:10],"image_cleanup":cleanup_images(ROWS[:10])})
    while True:
        remaining=remaining_rows()
        if not remaining:
            break
        planned,snap=plan_batch(remaining)
        if not planned:
            budget,snap=write_budget_bytes()
            need=estimate_pull_bytes(remaining[0], local_swebench_repos())
            charge=pull_charge_bytes(need)
            raise RuntimeError(
                "Paused: next instance "
                + remaining[0]["instance_id"]
                + f" needs ~{need / 1024**3:.1f}GiB (charged {charge / 1024**3:.1f}GiB), "
                + f"write budget {snap['write_budget_gb']}GiB "
                + f"(D_free {snap['host_d_free_gb']}GiB, vhd_slack {snap['vhd_slack_gb']}GiB, "
                + f"grow_allowed={snap['grow_allowed']}). "
                + "A pull is refused when it could leave D: under 5GiB."
            )
        batch_id=next_batch_id()
        batch=RUN/"batches"/batch_id
        batch.mkdir(parents=True,exist_ok=True)
        write_json(batch/"plan.json",{"planned_ids":[r["instance_id"] for r in planned],"disk":snap,
                                      "passes": 2 if PAIRED else 1})
        publish("image_prefetch",batch_id,extra={"planned":len(planned),"planned_ids":[r["instance_id"] for r in planned],
                                                  "passes": 2 if PAIRED else 1})
        rows=prefetch_rows(batch, planned)
        run_batch_pass(RUN, rows, batch, batch_id)
        if PAIRED:
            run_batch_pass(PAIRED, rows, PAIRED/"batches"/batch_id, batch_id)
        primary_grades=grade_map(RUN)
        paired_grades=grade_map(PAIRED) if PAIRED else None
        for row in rows:
            iid=row["instance_id"]
            if iid not in primary_grades:
                raise RuntimeError("Refusing to delete image before primary grade: "+iid)
            if paired_grades is not None and iid not in paired_grades:
                raise RuntimeError("Refusing to delete image before paired grade: "+iid)
        removed=cleanup_images(rows)
        ids=[row["instance_id"] for row in rows]
        write_json(batch/"completed.json",{"completed_at_utc":now(),"instance_ids":ids,"image_cleanup":removed,
                                            "passes": 2 if PAIRED else 1,"disk":disk_snapshot()})
        publish("batch_completed",batch_id,extra={"batch_size":len(ids),"passes": 2 if PAIRED else 1})
    stats,grades=publish("finished")
    assert set(grades)==set(IDS)
    write_json(RUN/"experience-results.json",{"manifest":manifest,"finished_at_utc":now(),"component":"experience-only",
               "instances":[grades[i] for i in IDS],
               "totals":{"selected":len(IDS),"generated":len(stats),"graded":len(grades),"resolved":sum(r["resolved"] for r in grades.values()),
                         "estimated_cost_usd":round(sum(s["estimated_cost_usd"] for s in stats),6),
                         "prompt_tokens":sum(s["prompt_tokens"] for s in stats),"completion_tokens":sum(s["completion_tokens"] for s in stats),
                         "api_calls":sum(s["api_calls"] for s in stats)}})
    if PAIRED:
        paired_grades=grade_map(PAIRED)
        assert set(paired_grades)==set(TAIL_IDS)
        paired_stats=[generation_stats(iid, PAIRED) for iid in TAIL_IDS]
        write_run_status(PAIRED, TAIL_IDS, "finished")
        write_json(PAIRED/"experience-results.json",{"manifest":read_json(PAIRED/"run-manifest.json"),"finished_at_utc":now(),
                   "component":"experience-only","paired_primary":project_reference(RUN, ROOT),
                   "instances":[paired_grades[iid] for iid in TAIL_IDS],
                   "totals":{"selected":len(TAIL_IDS),"generated":len(paired_stats),"graded":len(paired_grades),
                             "resolved":sum(row["resolved"] for row in paired_grades.values()),
                             "estimated_cost_usd":round(sum(row["estimated_cost_usd"] for row in paired_stats),6),
                             "prompt_tokens":sum(row["prompt_tokens"] for row in paired_stats),
                             "completion_tokens":sum(row["completion_tokens"] for row in paired_stats),
                             "api_calls":sum(row["api_calls"] for row in paired_stats)}})
except BaseException as exc:
    publish("attention_required",error=type(exc).__name__+": "+str(exc))
    (RUN/"orchestrator-error.txt").write_text(traceback.format_exc(),encoding="utf-8")
    if PAIRED and PAIRED.is_dir():
        try:
            write_run_status(PAIRED, TAIL_IDS or IDS[80:], "attention_required", error=type(exc).__name__+": "+str(exc))
        except Exception:
            pass
        (PAIRED/"orchestrator-error.txt").write_text(traceback.format_exc(),encoding="utf-8")
    raise
