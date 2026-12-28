"""Stage 03: Local sandboxed unit-test evaluation for C0 and C1 on BigCodeBench-Hard.

Executes BigCodeBench-Hard's unittest.TestCase suites in an isolated per-task Python
subprocess (Windows-compatible, avoiding Unix-only signal.SIGALRM / os.killpg),
assigns Pass/Fail labels R0 and R1, and persists results to `data/eval_{model}.jsonl`.

Supports checkpoint/resume by `task_id`, `--limit N`, parallel workers, and
`--canonical-check` to verify BigCodeBench's reference solutions locally.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tqdm import tqdm

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import (  # noqa: E402
    DATA_DIR,
    append_jsonl_record,
    load_bigcodebench_hard,
    load_jsonl,
    sanitize_model_tag,
    write_jsonl,
)

# Executed inside an isolated child Python process with a temporary cwd.
# Matches bigcodebench.eval.unsafe_execute semantics without Unix-only syscalls.
_SUBPROCESS_RUNNER = r"""
import builtins
import io
import json
import os
import sys
import traceback
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout

code_path, test_path, result_path = sys.argv[1], sys.argv[2], sys.argv[3]

with open(code_path, "r", encoding="utf-8") as fh:
    candidate_code = fh.read()
with open(test_path, "r", encoding="utf-8") as fh:
    test_code = fh.read()

# Force non-interactive matplotlib backend if matplotlib is imported
os.environ["MPLBACKEND"] = "Agg"

module_name = "__test__"
new_module = types.ModuleType(module_name)
new_module.__dict__.update({
    "__builtins__": builtins,
    "__file__": f"{module_name}.py",
    "__package__": None,
    "__doc__": None,
    "sys": sys,
    "os": os,
    "environ": os.environ,
})

result_payload = {
    "status": "fail",
    "passed": 0,
    "tests_run": 0,
    "num_failures": 0,
    "num_errors": 0,
    "error": "",
}

buf = io.StringIO()
try:
    full_code = candidate_code + "\n\n" + test_code
    with redirect_stdout(buf), redirect_stderr(buf):
        compiled = compile(full_code, f"{module_name}.py", "exec")
        exec(compiled, new_module.__dict__)
        sys.modules[module_name] = new_module

        loader = unittest.TestLoader()
        if hasattr(new_module, "TestCases"):
            suite = loader.loadTestsFromTestCase(getattr(new_module, "TestCases"))
        else:
            suite = loader.loadTestsFromModule(new_module)

        test_result = unittest.TestResult()
        suite.run(test_result)

    issues = test_result.failures + test_result.errors
    result_payload["tests_run"] = test_result.testsRun
    result_payload["num_failures"] = len(test_result.failures)
    result_payload["num_errors"] = len(test_result.errors)

    if test_result.testsRun > 0 and len(issues) == 0:
        result_payload["status"] = "pass"
        result_payload["passed"] = 1
    else:
        result_payload["status"] = "fail"
        result_payload["passed"] = 0
        if issues:
            first_test, first_trace = issues[0]
            result_payload["error"] = f"{first_test.id()}:\n{first_trace}"[-1500:]
        else:
            result_payload["error"] = "No unit tests were executed."
except SyntaxError as exc:
    result_payload["status"] = "syntax_error"
    result_payload["error"] = f"SyntaxError: {exc}"
except BaseException as exc:
    result_payload["status"] = "fail"
    result_payload["error"] = traceback.format_exc()[-1500:]

with open(result_path, "w", encoding="utf-8") as fh:
    json.dump(result_payload, fh, ensure_ascii=False)
    fh.flush()
    os.fsync(fh.fileno())

# Force immediate exit so stray non-daemon threads (e.g., socket/flask servers)
# created by benchmark tasks never hang interpreter shutdown.
os._exit(0)
"""


def _kill_process_tree(pid: int) -> None:
    """Terminate a child process and any spawned subprocesses safely across OSes."""
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
        except Exception:
            pass
    else:
        try:
            os.kill(pid, 9)
        except ProcessLookupError:
            pass


def evaluate_solution(
    candidate_code: str,
    test_code: str,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Run BigCodeBench unittest suite against `candidate_code` in an isolated subprocess."""
    start_time = time.perf_counter()

    if not candidate_code or not candidate_code.strip():
        return {
            "status": "empty",
            "passed": 0,
            "tests_run": 0,
            "num_failures": 0,
            "num_errors": 0,
            "error": "Empty extracted code.",
            "eval_sec": 0.0,
        }

    # Fast syntax pre-check before spawning a subprocess
    try:
        ast.parse(candidate_code)
    except SyntaxError as exc:
        return {
            "status": "syntax_error",
            "passed": 0,
            "tests_run": 0,
            "num_failures": 0,
            "num_errors": 1,
            "error": f"SyntaxError: {exc}",
            "eval_sec": round(time.perf_counter() - start_time, 4),
        }

    with tempfile.TemporaryDirectory(prefix="bcb_eval_", ignore_cleanup_errors=True) as tmpdir:
        tmp_path = Path(tmpdir)
        work_dir = tmp_path / "work"
        work_dir.mkdir(parents=True, exist_ok=True)

        runner_file = tmp_path / "_runner.py"
        code_file = tmp_path / "_candidate.py"
        test_file = tmp_path / "_test.py"
        result_file = tmp_path / "_result.json"
        stderr_file = tmp_path / "_stderr.log"

        runner_file.write_text(_SUBPROCESS_RUNNER, encoding="utf-8")
        code_file.write_text(candidate_code, encoding="utf-8")
        test_file.write_text(test_code, encoding="utf-8")

        env = os.environ.copy()
        env["MPLBACKEND"] = "Agg"
        env["PYTHONIOENCODING"] = "utf-8"
        env["TF_CPP_MIN_LOG_LEVEL"] = "3"

        with stderr_file.open("wb") as err_fh:
            proc = subprocess.Popen(
                [sys.executable, str(runner_file), str(code_file), str(test_file), str(result_file)],
                cwd=str(work_dir),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=err_fh,
                env=env,
            )

            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except Exception:
                    pass
                _kill_process_tree(proc.pid)
                try:
                    proc.wait(timeout=3)
                except Exception:
                    pass
                return {
                    "status": "timeout",
                    "passed": 0,
                    "tests_run": 0,
                    "num_failures": 0,
                    "num_errors": 1,
                    "error": f"Timed out after {timeout:.1f}s.",
                    "eval_sec": round(time.perf_counter() - start_time, 4),
                }

        elapsed = round(time.perf_counter() - start_time, 4)

        if result_file.exists():
            try:
                payload = json.loads(result_file.read_text(encoding="utf-8"))
                payload["eval_sec"] = elapsed
                return payload
            except json.JSONDecodeError:
                pass

        stderr_text = ""
        if stderr_file.exists():
            stderr_text = stderr_file.read_text(encoding="utf-8", errors="replace")[-1500:]
        return {
            "status": "fail",
            "passed": 0,
            "tests_run": 0,
            "num_failures": 0,
            "num_errors": 1,
            "error": stderr_text or f"Subprocess exited with code {proc.returncode} without result.",
            "eval_sec": elapsed,
        }


def classify_transition(r0_pass: int, r1_pass: int) -> str:
    """Categorize the Self-Review outcome transition from C0 to C1."""
    if r0_pass == 0 and r1_pass == 1:
        return "Fail->Pass"
    if r0_pass == 1 and r1_pass == 0:
        return "Pass->Fail"
    if r0_pass == 1 and r1_pass == 1:
        return "Pass->Pass"
    return "Fail->Fail"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 03: Evaluate C0 and C1 with BigCodeBench-Hard unit tests."
    )
    parser.add_argument(
        "--model",
        type=str,
        default="deepseek",
        help="Default model alias (backward-compatible with Phase 1).",
    )
    parser.add_argument(
        "--exp-tag",
        type=str,
        default=None,
        help="Experiment tag matching `raw_c1_{exp_tag}.jsonl` and `eval_{exp_tag}.jsonl` (default: --model).",
    )
    parser.add_argument(
        "--c0-model",
        type=str,
        default=None,
        help="Source C0 model alias matching `raw_c0_{c0_model}.jsonl` (auto-inferred from C1 metadata if omitted).",
    )
    parser.add_argument(
        "--c0-input",
        type=Path,
        default=None,
        help="Optional custom C0 JSONL path.",
    )
    parser.add_argument(
        "--c1-input",
        type=Path,
        default=None,
        help="Optional custom C1 JSONL path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output evaluation JSONL path (default: data/eval_{exp_tag}.jsonl).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only evaluate the first N paired tasks (for smoke testing, e.g., --limit 3).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="Timeout in seconds per unit-test execution (default: 30.0).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of concurrent evaluation subprocesses (default: 4).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-evaluate all target tasks from scratch, overwriting existing eval file.",
    )
    parser.add_argument(
        "--canonical-check",
        action="store_true",
        help="Verify BigCodeBench-Hard canonical solutions in the local environment.",
    )
    parser.add_argument(
        "--canonical-output",
        type=Path,
        default=DATA_DIR / "canonical_eval.jsonl",
        help="Path to save canonical check results (default: data/canonical_eval.jsonl).",
    )
    return parser.parse_args()


def run_canonical_check(
    tasks: list[dict[str, Any]],
    timeout: float,
    workers: int,
    output_path: Path | None = None,
) -> None:
    """Evaluate reference canonical_solution entries to verify the local test sandbox."""
    print(f"[03_evaluate] Running canonical solution sanity check on {len(tasks)} tasks...")
    passed = 0
    failed_items: list[tuple[str, str, str]] = []
    results_by_id: dict[str, dict[str, Any]] = {}

    def _eval_one(task: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        full_ref = task["code_prompt"] + "\n" + task["canonical_solution"]
        res = evaluate_solution(full_ref, task["test"], timeout=timeout)
        return task["task_id"], res

    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        futures = {executor.submit(_eval_one, t): t["task_id"] for t in tasks}
        for fut in tqdm(as_completed(futures), total=len(futures), desc="Canonical check"):
            tid, res = fut.result()
            results_by_id[tid] = {
                "task_id": tid,
                "canonical_pass": res["passed"],
                "status": res["status"],
                "tests_run": res["tests_run"],
                "error": res["error"],
                "eval_sec": res["eval_sec"],
                "timestamp": datetime.now(UTC).isoformat(),
            }
            if res["passed"] == 1:
                passed += 1
            else:
                failed_items.append((tid, res["status"], res["error"].splitlines()[-1] if res["error"] else ""))

    if output_path is not None:
        ordered_records = [results_by_id[t["task_id"]] for t in tasks if t["task_id"] in results_by_id]
        write_jsonl(output_path, ordered_records)
        print(f"[03_evaluate] Saved canonical evaluation snapshot to: {output_path}")

    print(f"[03_evaluate] Canonical pass rate: {passed}/{len(tasks)} ({100.0 * passed / len(tasks):.1f}%)")
    for tid, status, err in failed_items[:20]:
        print(f"  - {tid} [{status}]: {err}")


def main() -> None:
    args = parse_args()
    tasks = load_bigcodebench_hard()
    task_map = {t["task_id"]: t for t in tasks}

    if args.canonical_check:
        target = tasks[: args.limit] if args.limit else tasks
        save_path = args.canonical_output if args.limit is None else None
        run_canonical_check(target, timeout=args.timeout, workers=args.workers, output_path=save_path)
        return

    exp_tag = sanitize_model_tag(args.exp_tag or args.model)
    c1_path = args.c1_input or (DATA_DIR / f"raw_c1_{exp_tag}.jsonl")
    if not c1_path.exists():
        raise FileNotFoundError(f"C1 file not found: {c1_path}")

    c1_records = load_jsonl(c1_path)
    c1_map = {r["task_id"]: r for r in c1_records if r.get("task_id")}

    # Resolve C0 model alias: explicit --c0-model > C1 metadata > exp_tag
    inferred_c0 = None
    inferred_reviewer = exp_tag
    for rec in c1_records:
        if rec.get("c0_model_alias"):
            inferred_c0 = sanitize_model_tag(str(rec["c0_model_alias"]))
        if rec.get("reviewer_model_alias"):
            inferred_reviewer = sanitize_model_tag(str(rec["reviewer_model_alias"]))
        if inferred_c0:
            break

    c0_tag = sanitize_model_tag(args.c0_model) if args.c0_model else (inferred_c0 or exp_tag)
    c0_path = args.c0_input or (DATA_DIR / f"raw_c0_{c0_tag}.jsonl")
    output_path = args.output or (DATA_DIR / f"eval_{exp_tag}.jsonl")

    if not c0_path.exists():
        raise FileNotFoundError(f"C0 file not found: {c0_path}")

    c0_map = {r["task_id"]: r for r in load_jsonl(c0_path) if r.get("task_id")}

    paired_ids = [
        t["task_id"] for t in tasks if t["task_id"] in c0_map and t["task_id"] in c1_map
    ]
    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("--limit must be a positive integer.")
        paired_ids = paired_ids[: args.limit]

    if args.force and output_path.exists():
        output_path.unlink()

    completed_ids = {
        r["task_id"] for r in load_jsonl(output_path) if r.get("task_id") and "r0_pass" in r and "r1_pass" in r
    }
    pending_ids = [tid for tid in paired_ids if tid not in completed_ids]

    print(
        f"[03_evaluate] Exp: {exp_tag} (C0={c0_tag}, C1={c1_path.name}) | Paired tasks: {len(paired_ids)} "
        f"| Already evaluated: {len(paired_ids) - len(pending_ids)} | Pending: {len(pending_ids)}\n"
        f"[03_evaluate] Timeout: {args.timeout}s | Workers: {args.workers} | Output: {output_path}"
    )

    def _eval_pair(task_id: str) -> dict[str, Any]:
        task = task_map[task_id]
        test_code = task["test"]
        r0 = evaluate_solution(c0_map[task_id].get("extracted_code", ""), test_code, timeout=args.timeout)
        r1 = evaluate_solution(c1_map[task_id].get("extracted_code", ""), test_code, timeout=args.timeout)
        transition = classify_transition(r0["passed"], r1["passed"])
        return {
            "task_id": task_id,
            "exp_tag": exp_tag,
            "model_alias": exp_tag,
            "c0_model_alias": c0_tag,
            "reviewer_model_alias": inferred_reviewer,
            "r0_pass": r0["passed"],
            "r0_status": r0["status"],
            "r0_tests_run": r0["tests_run"],
            "r0_error": r0["error"],
            "r0_eval_sec": r0["eval_sec"],
            "r1_pass": r1["passed"],
            "r1_status": r1["status"],
            "r1_tests_run": r1["tests_run"],
            "r1_error": r1["error"],
            "r1_eval_sec": r1["eval_sec"],
            "transition": transition,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    if pending_ids:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
            futures = {executor.submit(_eval_pair, tid): tid for tid in pending_ids}
            for fut in tqdm(as_completed(futures), total=len(futures), desc=f"Evaluating ({exp_tag})"):
                record = fut.result()
                append_jsonl_record(output_path, record)

    # Print aggregate summary across all targeted paired tasks
    eval_map = {r["task_id"]: r for r in load_jsonl(output_path) if r.get("task_id") in set(paired_ids)}
    records = [eval_map[tid] for tid in paired_ids if tid in eval_map]
    n = len(records)
    if n == 0:
        print("[03_evaluate] No evaluation records found.")
        return

    c0_pass = sum(r["r0_pass"] for r in records)
    c1_pass = sum(r["r1_pass"] for r in records)
    f2p = sum(1 for r in records if r["transition"] == "Fail->Pass")
    p2f = sum(1 for r in records if r["transition"] == "Pass->Fail")
    p2p = sum(1 for r in records if r["transition"] == "Pass->Pass")
    f2f = sum(1 for r in records if r["transition"] == "Fail->Fail")

    print(
        f"\n[03_evaluate] Summary for {exp_tag} (n={n}):\n"
        f"  Pass@1 (C0): {c0_pass}/{n} ({100.0 * c0_pass / n:.2f}%)\n"
        f"  Pass@1 (C1): {c1_pass}/{n} ({100.0 * c1_pass / n:.2f}%)\n"
        f"  Delta      : {c1_pass - c0_pass:+d} ({100.0 * (c1_pass - c0_pass) / n:+.2f} pp)\n"
        f"  Transitions: Fail->Pass={f2p}, Pass->Fail={p2f}, Pass->Pass={p2p}, Fail->Fail={f2f}"
    )


if __name__ == "__main__":
    main()
