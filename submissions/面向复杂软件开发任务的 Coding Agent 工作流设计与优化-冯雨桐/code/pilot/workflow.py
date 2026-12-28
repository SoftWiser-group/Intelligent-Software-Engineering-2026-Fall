"""Frozen jsonlines A/B protocol. Start each arm in a new output directory."""
import argparse
import hashlib
import json
import os
import shutil
from subprocess import TimeoutExpired
import tempfile
import time
from pathlib import Path

from deepseek_harness import DeepSeekHarness
from runtime import ROOT, MODEL, MAX_OUTPUT, MAX_PER_CALL, PROVIDER, Meter, launcher, save
from acceptance import copy_project, evaluate

TASK = os.environ.get("SSE_BATCH_TASK")
TASK_ROOT = ROOT/".batch-inputs/experiment/tasks" if TASK else ROOT/"experiment/tasks"
SPEC = (TASK_ROOT / (TASK or "jsonlines") / "start.md").read_text()
COMMON = ("Work only from the provided benchmark specification in this disposable workspace. "
          "Use local Python tools. Do not fetch or inspect upstream code, installed target packages, "
          "benchmark infrastructure or external sources. Deliver the requested installable project.\n\n" + SPEC)
# Cumulative ceilings roll unspent tokens forward and reserve capacity for later roles.
CEILINGS = {"specification": 150_000, "acceptance-design": 450_000, "first-slice": 1_000_000,
            "second-slice": 1_550_000, "independent-review": 1_800_000, "bounded-repair": MAX_OUTPUT}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(arm, out, scratch, key, url):
    out.mkdir(parents=True, exist_ok=False)
    ws = scratch / "workspace"
    ws.mkdir()
    meter = Meter(key, url, out / "requests.json")
    history = []
    started = time.monotonic()
    clients = {}

    def turn(role, stage, directory, prompt):
        if arm == "B":
            meter.ceiling = CEILINGS[stage]
        control = scratch / role
        if role not in clients:
            control.mkdir()
            exe, home, env = launcher(control, directory, meter)
            clients[role] = DeepSeekHarness(profile="sdk-minimal", model=MODEL, provider=PROVIDER,
                reasoning_effort="high", max_tokens=MAX_PER_CALL, dsh_bin=str(exe), dsh_home=str(home),
                cwd=str(directory), base_url=f"http://127.0.0.1:{meter.port}/v1",
                api_key=meter.secret, env=env)
        print(f"{arm} {stage} started", flush=True)
        first = len(meter.rows)
        ts = time.monotonic()
        result = clients[role].run(prompt, session_id=role)
        entry = dict(role=role, stage=stage, prompt=prompt, answer=result.final_response,
                     finish=result.finish_reason, seconds=round(time.monotonic()-ts, 2),
                     calls=list(range(first+1, len(meter.rows)+1)))
        # Keep tool evidence and stage timing, omit private reasoning and internal credentials.
        tool_events = [e for e in result.events if "tool" in str(e.get("type", "")).lower()
                       or "tool" in str(e.get("kind", "")).lower()]
        (out / (stage+"-tools.json")).write_text(json.dumps(tool_events, ensure_ascii=False,
            indent=2).replace(meter.secret, "[local route]") + "\n")
        used = sum(r["charged_output"] for r in meter.rows)
        clipped = result.finish_reason == "max-tokens" or used >= meter.ceiling
        entry["cumulative_output_ceiling"] = meter.ceiling
        entry["limited_handoff"] = clipped and result.finish_reason != "completed"
        history.append(entry)
        save(out / "stages.json", history)
        print(f"{arm} {stage} {result.finish_reason} ({len(meter.rows)-first} calls)", flush=True)
        if arm == "B" and entry["limited_handoff"]:
            return result.final_response or "Stage reached its output allowance. Inspect the workspace and use the acceptance evidence."
        if result.finish_reason in ("error", "failed", "cancelled", "aborted") or not result.final_response:
            raise RuntimeError(f"DSH {role} {result.finish_reason}: {result.final_response[:500]}")
        return result.final_response

    def gate(name, checks):
        if TASK and not checks.is_file():
            message = "The test designer did not deliver the acceptance file. No acceptance tests executed."
            (out/(name+".txt")).write_text(message)
            return 5, message
        if not TASK:
            return evaluate(ws, checks, scratch/name, out/(name+".txt"))
        try:
            return evaluate(ws, checks, scratch/name, out/(name+".txt"))
        except (RuntimeError, TimeoutExpired) as exc:
            log = out/(name+".txt")
            detail = log.read_text()[-5000:] if log.exists() else str(exc)
            log.write_text(detail)
            return 2, "Acceptance could not complete. " + detail

    try:
        if arm == "A":
            turn("author", "autonomous", ws, COMMON)
        else:
            plan_dir = scratch / "plan-work"
            plan_dir.mkdir()
            plan = turn("planner", "specification", plan_dir, COMMON +
                "\nROLE: planner only. Return a concise contract matrix (ID, behavior, edge case, observable result), "
                "divide delivery into two ordered implementation slices. Use at most 12 rows, 450 words. No code or files.")
            test_dir = scratch / "test-work"
            test_dir.mkdir()
            turn("test_designer", "acceptance-design", test_dir, COMMON +
                "\nROLE: independent acceptance-test designer. Before any implementation, write ONE pytest file "
                "acceptance_pilot.py with compact black-box tests sampled across requirements and edge cases. "
                "Select 12 to 16 high-value cases. Write the test file immediately, using public API and justified expectations only. No implementation. Verify it compiles. "
                "Summarize coverage and uncertainties.\nPlanner handoff:\n"+plan)
            checks = test_dir / "acceptance_pilot.py"
            if checks.is_file() and not checks.is_symlink():
                shutil.copyfile(checks, out / checks.name)
            elif TASK:
                checks = out / "undelivered-acceptance.py"
            else:
                raise RuntimeError("Acceptance file missing")
            turn("author", "first-slice", ws, COMMON + "\nImplement the first slice promptly and run at most two focused checks. Leave broad compatibility testing and scaffolding for later. "
                 "A later turn completes the second slice.\nPlanner handoff:\n"+plan)
            first_rc, first_log = gate("first-gate", checks)
            turn("author", "second-slice", ws, "Complete the second slice and finish the installable project. "
                 "Use the first acceptance output to prioritise. Deliver working code and installable packaging before documentation. Run one regression command, then hand off."
                 f"\nAcceptance exit {first_rc}:\n"+first_log)
            rc, log = gate("second-gate", checks)
            copy_project(ws, out/"before-review")
            review_dir = scratch / "review-work"
            copy_project(ws, review_dir)
            review = turn("reviewer", "independent-review", review_dir, COMMON +
                "\nROLE: reviewer. Inspect this snapshot; you cannot modify the submission. Identify concrete "
                "up to three unmet contracts with requirement and code evidence. Run at most two focused probes. Answer in under 250 words. "
                "First line APPROVE or REVISE. For REVISE give a short prioritized repair list.\nPlan:\n"+plan+
                f"\nAcceptance exit {rc}:\n"+log)
            repair = rc != 0 or review.splitlines()[0].strip().upper() != "APPROVE"
            if repair:
                turn("author", "bounded-repair", ws, "One final repair pass. Check the review against the "
                     "specification, make the most valuable supported fixes promptly, run one regression check.\n"+review+"\nAcceptance:\n"+log)
            final_rc, _ = gate("final-gate", checks)
            save(out/"decision.json", dict(first_exit=first_rc, second_exit=rc, repair=repair,
                 final_exit=final_rc, test_sha256=digest(checks) if checks.is_file() else None))
        save(out / "run.json", dict(arm=arm, model=MODEL, reasoning_effort="high",
            wall_seconds=round(time.monotonic()-started,2), spec_sha256=hashlib.sha256(SPEC.encode()).hexdigest()))
    finally:
        for client in clients.values():
            client.close()
        meter.close()
        copy_project(ws, out / "workspace")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arm", choices=("A","B"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    work = os.environ.get("SSE_BATCH_SCRATCH")
    key = os.environ.pop("SSE_API_KEY")
    url = os.environ.pop("SSE_BASE_URL", "https://llmapi.bilibili.co/v1")
    # Do not propagate unrelated host credentials to tool processes.
    for name in list(os.environ):
        if name not in {"PATH","HOME","TMPDIR","LANG","LC_ALL"}:
            del os.environ[name]
    if work:
        run(args.arm, args.output.resolve(), Path(work), key, url)
    else:
        with tempfile.TemporaryDirectory(prefix="sse-dsh-", dir="/private/tmp") as tmp:
            run(args.arm, args.output.resolve(), Path(tmp), key, url)
