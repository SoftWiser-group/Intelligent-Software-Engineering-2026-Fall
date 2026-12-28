"""D-Drive Git Worktree Sandbox, Leak-Free Internal CI Runner, and Official SWE-bench Test-Patch Harness."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CACHE_D_ROOT = PROJECT_ROOT / ".cache_d"
TMP_D_DIR = CACHE_D_ROOT / "tmp"
SANDBOX_VENV_PYTHON = CACHE_D_ROOT / "swebench_venv" / "Scripts" / "python.exe"
REPOS_ROOT = PROJECT_ROOT / "data" / "swebench" / "repos"
WORKTREES_ROOT = CACHE_D_ROOT / "worktrees"


def repo_to_slug(repo: str) -> str:
    return repo.strip().replace("/", "__")


def _kill_process_tree(pid: int) -> None:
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
        except Exception:
            pass


def build_sandbox_env(worktree_dir: Path) -> dict[str, str]:
    """Construct isolated environment variables pointing PYTHONPATH & temp dirs to D: drive."""
    TMP_D_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    py_paths: list[str] = []
    if (worktree_dir / "src").is_dir():
        py_paths.append(str(worktree_dir / "src"))
    py_paths.append(str(worktree_dir))
    env["PYTHONPATH"] = os.pathsep.join(py_paths)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["MPLBACKEND"] = "Agg"
    env["TMP"] = str(TMP_D_DIR)
    env["TEMP"] = str(TMP_D_DIR)
    env["TMPDIR"] = str(TMP_D_DIR)
    env["PIP_CACHE_DIR"] = str(CACHE_D_ROOT / "pip")
    env["HF_HOME"] = str(CACHE_D_ROOT / "hf")
    return env


def run_cmd_with_timeout(
    cmd: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout: float = 90.0,
) -> tuple[int, str, bool, float]:
    """Execute command safely with process-tree cleanup on timeout.

    Returns `(returncode, combined_output, timed_out, elapsed_sec)`.
    """
    t0 = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        out_b, err_b = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            proc.kill()
        except Exception:
            pass
        _kill_process_tree(proc.pid)
        try:
            out_b, err_b = proc.communicate(timeout=3)
        except Exception:
            out_b, err_b = b"", b""

    elapsed = round(time.perf_counter() - t0, 4)
    stdout_s = (out_b or b"").decode("utf-8", errors="replace")
    stderr_s = (err_b or b"").decode("utf-8", errors="replace")
    combined = (stdout_s + ("\n" + stderr_s if stderr_s else "")).strip()
    rc = -9 if timed_out else int(proc.returncode or 0)
    return rc, combined, timed_out, elapsed


def ensure_worktree_at_commit(repo: str, base_commit: str, worker_tag: str = "w0") -> Path:
    """Create or reset an isolated git worktree on D: drive checked out cleanly at `base_commit`."""
    slug = repo_to_slug(repo)
    mirror_dir = REPOS_ROOT / slug
    if not (mirror_dir / ".git").exists():
        raise FileNotFoundError(f"Base mirror repository not found at {mirror_dir}")

    wt_dir = WORKTREES_ROOT / worker_tag / slug
    wt_dir.parent.mkdir(parents=True, exist_ok=True)

    # Ensure commit object is available in mirror
    chk = subprocess.run(
        ["git", "cat-file", "-t", base_commit],
        cwd=str(mirror_dir),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if chk.returncode != 0:
        subprocess.run(
            ["git", "fetch", "--depth=1", "origin", base_commit],
            cwd=str(mirror_dir),
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )

    git_cfg = ["-c", "core.autocrlf=false", "-c", "core.longpaths=true"]
    if not wt_dir.exists() or not (wt_dir / ".git").exists():
        subprocess.run(
            ["git", *git_cfg, "worktree", "prune"],
            cwd=str(mirror_dir),
            capture_output=True,
            timeout=30,
            check=False,
        )
        subprocess.run(
            ["git", *git_cfg, "worktree", "add", "--force", "--detach", str(wt_dir), base_commit],
            cwd=str(mirror_dir),
            capture_output=True,
            text=True,
            timeout=180,
            check=True,
        )
    else:
        reset_worktree(wt_dir, base_commit)

    return wt_dir


def _clear_stale_git_locks(wt_dir: Path) -> None:
    """Remove stale `index.lock` files if a prior git subprocess was killed mid-checkout."""
    git_ptr = wt_dir / ".git"
    if git_ptr.is_file():
        try:
            txt = git_ptr.read_text(encoding="utf-8", errors="replace").strip()
            if txt.startswith("gitdir:"):
                gdir = Path(txt.split("gitdir:", 1)[1].strip())
                if not gdir.is_absolute():
                    gdir = (wt_dir / gdir).resolve()
                lock_f = gdir / "index.lock"
                if lock_f.exists():
                    lock_f.unlink(missing_ok=True)
        except Exception:
            pass
    elif git_ptr.is_dir():
        (git_ptr / "index.lock").unlink(missing_ok=True)


def reset_worktree(wt_dir: Path, base_commit: str) -> None:
    """Hard-reset and clean untracked files in `wt_dir` back to `base_commit`."""
    _clear_stale_git_locks(wt_dir)
    git_cfg = ["-c", "core.autocrlf=false", "-c", "core.longpaths=true"]
    subprocess.run(
        ["git", *git_cfg, "reset", "--hard"],
        cwd=str(wt_dir),
        capture_output=True,
        timeout=60,
        check=False,
    )
    subprocess.run(
        ["git", *git_cfg, "clean", "-fdx"],
        cwd=str(wt_dir),
        capture_output=True,
        timeout=60,
        check=False,
    )
    res = subprocess.run(
        ["git", *git_cfg, "checkout", "-f", "--detach", base_commit],
        cwd=str(wt_dir),
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"git checkout {base_commit} failed in {wt_dir}: {res.stderr}")
    subprocess.run(
        ["git", *git_cfg, "clean", "-fdx"],
        cwd=str(wt_dir),
        capture_output=True,
        timeout=60,
        check=False,
    )


def apply_unified_diff(wt_dir: Path, diff_text: str) -> tuple[bool, str]:
    """Apply a unified git diff cleanly to `wt_dir`."""
    if not diff_text or not diff_text.strip():
        return True, ""
    TMP_D_DIR.mkdir(parents=True, exist_ok=True)
    tmp_patch = TMP_D_DIR / f"patch_{os.getpid()}_{time.time_ns()}.diff"
    try:
        normalized = diff_text.replace("\r\n", "\n")
        if not normalized.endswith("\n"):
            normalized += "\n"
        tmp_patch.write_bytes(normalized.encode("utf-8"))
        for extra_args in (["--whitespace=nowarn"], ["--whitespace=nowarn", "-C1"]):
            proc = subprocess.run(
                ["git", "apply", *extra_args, str(tmp_patch)],
                cwd=str(wt_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            if proc.returncode == 0:
                return True, ""
        return False, (proc.stderr or proc.stdout or "git apply failed").strip()
    finally:
        tmp_patch.unlink(missing_ok=True)


def extract_diff_files(diff_text: str) -> list[str]:
    files: list[str] = []
    for m in re.finditer(r"^diff --git a/(\S+)\s+b/(\S+)", diff_text or "", flags=re.MULTILINE):
        b_path = m.group(2)
        if b_path != "/dev/null" and b_path not in files:
            files.append(b_path)
        elif m.group(1) != "/dev/null" and m.group(1) not in files:
            files.append(m.group(1))
    return files


# ---------------------------------------------------------------------------
# Test Runner & Output Parsers (Django unittest & Pytest / SymPy)
# ---------------------------------------------------------------------------

_DJANGO_VERBOSE_HEADER_RE = re.compile(
    r"^(test_[A-Za-z0-9_]+)\s+\(([A-Za-z0-9_.]+)\)(?:\s+\.\.\.\s+(ok|FAIL|ERROR|skipped.*|expected failure|unexpected success))?\s*$"
)
_DJANGO_STATUS_TAIL_RE = re.compile(
    r"\.\.\.\s+(ok|FAIL|ERROR|skipped.*|expected failure|unexpected success)\s*$"
)
_DJANGO_FAIL_HEADER_RE = re.compile(
    r"^(?:FAIL|ERROR):\s+(test_[A-Za-z0-9_]+)\s+\(([A-Za-z0-9_.]+)\)"
)

_PYTEST_SUMMARY_LINE_RE = re.compile(
    r"^(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\s+(.+?)(?:\s+-\s+.*)?$"
)


def _django_id_aliases(method_name: str, qual: str) -> list[str]:
    """Normalize Python 3.11 `(mod.Cls.test_x)` to also match SWE-bench `(mod.Cls)`."""
    aliases = [f"{method_name} ({qual})"]
    if qual.endswith(f".{method_name}"):
        cls_qual = qual[: -(len(method_name) + 1)]
        aliases.append(f"{method_name} ({cls_qual})")
    return aliases


def parse_django_runtests_output(output: str) -> tuple[set[str], set[str]]:
    """Parse Django `runtests.py --verbosity 2` output into `(passed_ids, failed_ids)`."""
    passed: set[str] = set()
    failed: set[str] = set()

    pending_test: tuple[str, str] | None = None
    for raw_ln in (output or "").splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue

        m_fail_hdr = _DJANGO_FAIL_HEADER_RE.match(ln)
        if m_fail_hdr:
            m_name, qual = m_fail_hdr.group(1), m_fail_hdr.group(2)
            for al in _django_id_aliases(m_name, qual):
                failed.add(al)
                passed.discard(al)
            pending_test = None
            continue

        m = _DJANGO_VERBOSE_HEADER_RE.match(ln)
        if m:
            m_name, qual, status = m.group(1), m.group(2), m.group(3)
            if status is not None:
                st_low = status.lower()
                is_ok = st_low == "ok" or st_low.startswith("skipped") or st_low == "expected failure"
                for al in _django_id_aliases(m_name, qual):
                    if is_ok and al not in failed:
                        passed.add(al)
                    elif not is_ok:
                        failed.add(al)
                        passed.discard(al)
                pending_test = None
            else:
                pending_test = (m_name, qual)
            continue

        if pending_test is not None:
            m_tail = _DJANGO_STATUS_TAIL_RE.search(ln)
            if m_tail:
                m_name, qual = pending_test
                doc_desc = ln[: m_tail.start()].strip()
                st_low = m_tail.group(1).lower()
                is_ok = st_low == "ok" or st_low.startswith("skipped") or st_low == "expected failure"
                id_candidates = _django_id_aliases(m_name, qual)
                if doc_desc:
                    id_candidates.append(doc_desc)
                for al in id_candidates:
                    if is_ok and al not in failed:
                        passed.add(al)
                    elif not is_ok:
                        failed.add(al)
                        passed.discard(al)
                pending_test = None

    return passed, failed


def parse_pytest_ra_output(output: str) -> tuple[set[str], set[str]]:
    """Parse `pytest -rA` output into `(passed_ids, failed_ids)` supporting nodeids and bare func names."""
    passed: set[str] = set()
    failed: set[str] = set()
    bare_failed: set[str] = set()
    bare_passed: set[str] = set()

    for raw_ln in (output or "").splitlines():
        ln = raw_ln.strip()
        m = _PYTEST_SUMMARY_LINE_RE.match(ln)
        if not m:
            continue
        outcome, nodeid = m.group(1), m.group(2).strip().replace("\\", "/")
        # Extract bare test function name (e.g. `path/test_x.py::Cls::test_foo[1]` -> `test_foo`)
        tail_item = nodeid.split("::")[-1]
        bare_func = tail_item.split("[")[0]

        if outcome in {"PASSED", "SKIPPED", "XFAIL"}:
            if nodeid not in failed:
                passed.add(nodeid)
            if outcome == "PASSED":
                bare_passed.add(bare_func)
        elif outcome in {"FAILED", "ERROR", "XPASS"}:
            failed.add(nodeid)
            passed.discard(nodeid)
            bare_failed.add(bare_func)

    for bf in bare_failed:
        failed.add(bf)
        passed.discard(bf)
    for bp in bare_passed:
        if bp not in bare_failed:
            passed.add(bp)

    return passed, failed


def _django_files_to_labels(test_files: list[str]) -> list[str]:
    labels: list[str] = []
    for tf in test_files:
        norm = tf.replace("\\", "/").strip("/")
        if norm.startswith("tests/"):
            norm = norm[len("tests/") :]
        if norm.endswith(".py"):
            norm = norm[:-3]
        if norm.endswith("/__init__"):
            norm = norm[: -len("/__init__")]
        lbl = norm.replace("/", ".")
        if lbl and lbl not in labels:
            labels.append(lbl)
    return labels


def run_repo_test_files(
    repo: str,
    wt_dir: Path,
    test_files: list[str],
    timeout: float = 90.0,
) -> tuple[int, str, bool, float, set[str], set[str]]:
    """Execute specified repository test files and return `(rc, output, timed_out, sec, passed_ids, failed_ids)`."""
    py_exe = str(SANDBOX_VENV_PYTHON)
    env = build_sandbox_env(wt_dir)

    existing_files = [tf for tf in test_files if (wt_dir / tf).exists()]
    if not existing_files:
        return 1, "No matching test files exist in worktree.", False, 0.0, set(), set()

    if repo == "django/django":
        labels = _django_files_to_labels(existing_files)
        cmd = [
            py_exe,
            "tests/runtests.py",
            "--verbosity",
            "2",
            "--settings=test_sqlite",
            "--parallel",
            "1",
            *labels,
        ]
        rc, out, to, sec = run_cmd_with_timeout(cmd, cwd=wt_dir, env=env, timeout=timeout)
        passed_ids, failed_ids = parse_django_runtests_output(out)
        return rc, out, to, sec, passed_ids, failed_ids

    # Pytest-based execution (sympy, pytest, requests, flask, etc.)
    created_pytest_ver = False
    pytest_ver_file = wt_dir / "src" / "_pytest" / "_version.py"
    if repo == "pytest-dev/pytest" and (wt_dir / "src" / "_pytest").is_dir() and not pytest_ver_file.exists():
        pytest_ver_file.write_text('version = "7.2.0.dev0"\nversion_tuple = (7, 2, 0, "dev0")\n', encoding="utf-8")
        created_pytest_ver = True

    try:
        cache_dir = TMP_D_DIR / f"pytest_cache_{os.getpid()}"
        cmd = [
            py_exe,
            "-m",
            "pytest",
            "-rA",
            "--tb=short",
            "--no-header",
            "-o",
            "addopts=",
            "-o",
            f"cache_dir={cache_dir}",
            *existing_files,
        ]
        rc, out, to, sec = run_cmd_with_timeout(cmd, cwd=wt_dir, env=env, timeout=timeout)
        passed_ids, failed_ids = parse_pytest_ra_output(out)
        return rc, out, to, sec, passed_ids, failed_ids
    finally:
        if created_pytest_ver:
            pytest_ver_file.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# 1. OFFICIAL BLIND HARNESS (ONLY FOR GOLD VERIFICATION & FINAL EVALUATION)
# ---------------------------------------------------------------------------


@dataclass
class OfficialEvalResult:
    instance_id: str
    resolved: bool
    patch_applied: bool
    f2p_passed: int
    f2p_total: int
    p2p_passed: int
    p2p_total: int
    timed_out: bool
    eval_sec: float
    error_summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "resolved": self.resolved,
            "patch_applied": self.patch_applied,
            "f2p_passed": self.f2p_passed,
            "f2p_total": self.f2p_total,
            "p2p_passed": self.p2p_passed,
            "p2p_total": self.p2p_total,
            "timed_out": self.timed_out,
            "eval_sec": self.eval_sec,
            "error_summary": self.error_summary,
        }


def evaluate_official_harness(
    task_row: dict[str, Any],
    model_patch: str,
    worker_tag: str = "eval0",
    timeout: float = 120.0,
) -> OfficialEvalResult:
    """Evaluate `model_patch` against official hidden `test_patch` (`FAIL_TO_PASS` & `PASS_TO_PASS`).

    Always resets the worktree back to clean `base_commit` in `finally` so `test_patch` never leaks.
    """
    instance_id = str(task_row["instance_id"])
    repo = str(task_row["repo"])
    base_commit = str(task_row["base_commit"])
    test_patch = str(task_row["test_patch"])
    f2p_list: list[str] = (
        json.loads(task_row["FAIL_TO_PASS"])
        if isinstance(task_row["FAIL_TO_PASS"], str)
        else list(task_row["FAIL_TO_PASS"])
    )
    p2p_list: list[str] = (
        json.loads(task_row["PASS_TO_PASS"])
        if isinstance(task_row["PASS_TO_PASS"], str)
        else list(task_row["PASS_TO_PASS"])
    )

    t0 = time.perf_counter()
    wt_dir = ensure_worktree_at_commit(repo, base_commit, worker_tag=worker_tag)
    try:
        if model_patch and model_patch.strip():
            ok_model, err_m = apply_unified_diff(wt_dir, model_patch)
            if not ok_model:
                return OfficialEvalResult(
                    instance_id=instance_id,
                    resolved=False,
                    patch_applied=False,
                    f2p_passed=0,
                    f2p_total=len(f2p_list),
                    p2p_passed=0,
                    p2p_total=len(p2p_list),
                    timed_out=False,
                    eval_sec=round(time.perf_counter() - t0, 4),
                    error_summary=f"model_patch failed to apply: {err_m[:400]}",
                )

        ok_test, err_t = apply_unified_diff(wt_dir, test_patch)
        if not ok_test:
            return OfficialEvalResult(
                instance_id=instance_id,
                resolved=False,
                patch_applied=True,
                f2p_passed=0,
                f2p_total=len(f2p_list),
                p2p_passed=0,
                p2p_total=len(p2p_list),
                timed_out=False,
                eval_sec=round(time.perf_counter() - t0, 4),
                error_summary=f"official test_patch failed to apply: {err_t[:400]}",
            )

        test_files = extract_diff_files(test_patch)
        rc, out, timed_out, _, passed_ids, failed_ids = run_repo_test_files(
            repo=repo,
            wt_dir=wt_dir,
            test_files=test_files,
            timeout=timeout,
        )

        def _id_passed(tid: str) -> bool:
            norm_tid = tid.replace("\\", "/")
            if norm_tid in failed_ids:
                return False
            if norm_tid in passed_ids:
                return True
            return False

        f2p_ok = sum(1 for tid in f2p_list if _id_passed(tid))
        p2p_ok = sum(1 for tid in p2p_list if _id_passed(tid))
        resolved = (
            (not timed_out)
            and len(f2p_list) > 0
            and f2p_ok == len(f2p_list)
            and p2p_ok == len(p2p_list)
        )
        err_tail = "" if resolved else out[-800:]
        return OfficialEvalResult(
            instance_id=instance_id,
            resolved=resolved,
            patch_applied=True,
            f2p_passed=f2p_ok,
            f2p_total=len(f2p_list),
            p2p_passed=p2p_ok,
            p2p_total=len(p2p_list),
            timed_out=timed_out,
            eval_sec=round(time.perf_counter() - t0, 4),
            error_summary=err_tail,
        )
    finally:
        reset_worktree(wt_dir, base_commit)


# ---------------------------------------------------------------------------
# 2. LEAK-FREE INTERNAL CI RUNNER (USED DURING REPAIR & ROUTING ROUNDS)
# ---------------------------------------------------------------------------


@dataclass
class InternalCIResult:
    internal_passed: int
    status: str
    repro_valid: int
    repro_passed: int
    existing_tests_run: int
    existing_tests_failed: int
    p2p_regression_count: int
    total_tests_run: int
    total_failures: int
    raw_error: str
    eval_sec: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "internal_passed": self.internal_passed,
            "status": self.status,
            "repro_valid": self.repro_valid,
            "repro_passed": self.repro_passed,
            "existing_tests_run": self.existing_tests_run,
            "existing_tests_failed": self.existing_tests_failed,
            "p2p_regression_count": self.p2p_regression_count,
            "tests_run": self.total_tests_run,
            "failed_tests_count": self.total_failures,
            "raw_error": self.raw_error,
            "eval_sec": self.eval_sec,
        }


def run_reproduction_script(
    wt_dir: Path,
    repro_code: str,
    timeout: float = 30.0,
) -> tuple[int, str, bool, float]:
    """Execute standalone `repro_code` against `wt_dir` without leaving untracked files."""
    if not repro_code or not repro_code.strip():
        return -1, "No reproduction script available.", False, 0.0
    TMP_D_DIR.mkdir(parents=True, exist_ok=True)
    repro_path = TMP_D_DIR / f"acr_repro_{os.getpid()}_{time.time_ns()}.py"
    created_pytest_ver = False
    pytest_ver_file = wt_dir / "src" / "_pytest" / "_version.py"
    if (wt_dir / "src" / "_pytest").is_dir() and not pytest_ver_file.exists():
        pytest_ver_file.write_text('version = "7.2.0.dev0"\nversion_tuple = (7, 2, 0, "dev0")\n', encoding="utf-8")
        created_pytest_ver = True
    try:
        repro_path.write_text(repro_code, encoding="utf-8")
        env = build_sandbox_env(wt_dir)
        rc, out, to, sec = run_cmd_with_timeout(
            [str(SANDBOX_VENV_PYTHON), str(repro_path)],
            cwd=wt_dir,
            env=env,
            timeout=timeout,
        )
        return rc, out, to, sec
    finally:
        repro_path.unlink(missing_ok=True)
        if created_pytest_ver:
            pytest_ver_file.unlink(missing_ok=True)


def evaluate_internal_ci(
    repo: str,
    wt_dir: Path,
    repro_code: str,
    repro_valid: bool,
    existing_test_files: list[str],
    baseline_passed_test_ids: set[str],
    patch_apply_failed: int = 0,
    syntax_error: int = 0,
    patch_error_message: str = "",
    timeout: float = 75.0,
) -> InternalCIResult:
    """Run leak-free internal CI (generated `repro_code` + existing repo tests at `base_commit`)."""
    t0 = time.perf_counter()

    if patch_apply_failed == 1:
        return InternalCIResult(
            internal_passed=0,
            status="patch_apply_error",
            repro_valid=int(repro_valid),
            repro_passed=0,
            existing_tests_run=0,
            existing_tests_failed=0,
            p2p_regression_count=0,
            total_tests_run=0,
            total_failures=1,
            raw_error=patch_error_message or "PatchApplyError",
            eval_sec=round(time.perf_counter() - t0, 4),
        )

    if syntax_error == 1:
        return InternalCIResult(
            internal_passed=0,
            status="syntax_error",
            repro_valid=int(repro_valid),
            repro_passed=0,
            existing_tests_run=0,
            existing_tests_failed=0,
            p2p_regression_count=0,
            total_tests_run=0,
            total_failures=1,
            raw_error=patch_error_message or "SyntaxError",
            eval_sec=round(time.perf_counter() - t0, 4),
        )

    error_chunks: list[str] = []
    timed_out_any = False

    # 1. Run standalone reproduction script (if valid on base_commit)
    repro_passed = 0
    repro_ran = 0
    if repro_valid and repro_code.strip():
        repro_ran = 1
        r_rc, r_out, r_to, _ = run_reproduction_script(wt_dir, repro_code, timeout=30.0)
        if r_to:
            timed_out_any = True
            error_chunks.append("[Reproduction Script Timed Out after 30.0s]\n" + r_out[-700:])
        elif r_rc == 0:
            repro_passed = 1
        else:
            error_chunks.append("[Reproduction Script Failed]\n" + (r_out[-900:] or f"Exit code {r_rc}"))

    # 2. Run localized existing repository test files (regression + related tests)
    ex_run = 0
    ex_failed = 0
    p2p_reg = 0
    if existing_test_files:
        rc_ex, out_ex, to_ex, _, passed_ids, failed_ids = run_repo_test_files(
            repo=repo,
            wt_dir=wt_dir,
            test_files=existing_test_files,
            timeout=timeout,
        )
        if to_ex:
            timed_out_any = True
            ex_failed = max(1, len(failed_ids))
            error_chunks.append("[Existing Repo Tests Timed Out]\n" + out_ex[-700:])
        else:
            ex_run = len(passed_ids) + len(failed_ids)
            ex_failed = len(failed_ids)
            # Count regressions: tests that PASSED on clean base_commit but now FAIL
            p2p_reg = len(baseline_passed_test_ids.intersection(failed_ids))
            if ex_failed > 0 or (rc_ex != 0 and ex_run == 0):
                if ex_run == 0 and rc_ex != 0:
                    ex_failed = 1
                reg_note = f" (introduced {p2p_reg} regressions!)" if p2p_reg > 0 else ""
                error_chunks.append(f"[Existing Repo Tests Failed{reg_note}]\n" + out_ex[-1100:])

    total_run = repro_ran + ex_run
    repro_fail = (1 - repro_passed) if repro_ran == 1 else 0
    total_failures = repro_fail + ex_failed

    if timed_out_any:
        status = "timeout"
        internal_passed = 0
    elif total_run > 0 and total_failures == 0 and p2p_reg == 0 and (repro_passed == 1 or not repro_valid):
        # Note: if repro_valid is False and existing tests all passed on base_commit too,
        # require repro_valid or at least previously-failing existing test fixed; handled by caller if needed.
        status = "pass" if repro_valid else "no_repro_signal"
        internal_passed = 1 if repro_valid else 0
        if not repro_valid:
            error_chunks.append(
                "[Internal CI Notice] Existing regression tests passed, but no standalone reproduction "
                "failure was triggered; double-check all edge cases in the issue specification."
            )
            total_failures = 1
    else:
        status = "fail"
        internal_passed = 0

    return InternalCIResult(
        internal_passed=internal_passed,
        status=status,
        repro_valid=int(repro_valid),
        repro_passed=repro_passed,
        existing_tests_run=ex_run,
        existing_tests_failed=ex_failed,
        p2p_regression_count=p2p_reg,
        total_tests_run=total_run,
        total_failures=max(0 if internal_passed == 1 else 1, total_failures),
        raw_error="\n\n".join(error_chunks)[-1800:] if internal_passed == 0 else "",
        eval_sec=round(time.perf_counter() - t0, 4),
    )
