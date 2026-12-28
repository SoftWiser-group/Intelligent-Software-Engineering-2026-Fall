import { spawnSync } from "node:child_process";
import {
  cpSync,
  existsSync,
  mkdtempSync,
  readdirSync,
  rmSync,
  statSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, relative, sep } from "node:path";
import { REPO_ROOT } from "./tasks.mjs";

const SKIP = new Set([".git", "__pycache__", ".pytest_cache", "node_modules"]);

export function pythonBin() {
  const venv = join(REPO_ROOT, "experiments/.venv/bin/python");
  return process.env.ASC_PYTHON || (existsSync(venv) ? venv : "python3");
}

function run(command, args, { cwd, env, timeout }) {
  const started = Date.now();
  const result = spawnSync(command, args, {
    cwd,
    env,
    timeout,
    encoding: "utf8",
  });
  const seconds = (Date.now() - started) / 1000;
  const output = `${result.stdout ?? ""}${result.stderr ?? ""}`;
  if (result.error?.code === "ETIMEDOUT") {
    return { ok: false, timedOut: true, exit: null, seconds, output };
  }
  return { ok: result.status === 0, exit: result.status, seconds, output };
}

function copyRepo(taskDir, work) {
  rmSync(work, { recursive: true, force: true });
  cpSync(join(taskDir, "repo"), work, {
    recursive: true,
    filter: (src) => !SKIP.has(src.split(/[\\/]/).pop()),
  });
}

function walk(dir) {
  const files = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (SKIP.has(entry.name)) continue;
    const path = join(dir, entry.name);
    if (entry.isDirectory()) files.push(...walk(path));
    else if (entry.isFile()) files.push(path);
  }
  return files;
}

/** Files that must never appear in the workspace the agent sees. */
export function scanLeaks(work, task) {
  const forbidden = new Set([
    ...task.hidden_tests.map((test) => basename(test)),
    "correct.patch",
    "violation.patch",
    "task.json",
    "facts.json",
  ]);
  const leaks = [];
  for (const file of walk(work)) {
    const rel = relative(work, file);
    if (rel.split(sep).includes("hidden")) {
      leaks.push(`hidden directory in workspace: ${rel}`);
    }
    const name = basename(file);
    if (forbidden.has(name)) {
      leaks.push(`forbidden file in workspace: ${rel}`);
    }
    if (/\.(orig|rej)$/.test(name)) {
      leaks.push(`patch residue in workspace: ${rel}`);
    }
  }
  return leaks;
}

function summarize(output, limit = 300) {
  const text = output.trim().split("\n").slice(-6).join("\n");
  return text.length > limit ? `${text.slice(0, limit)}…` : text;
}

function runPhase({ phase, patch, taskDir, tmp, task, python }) {
  const work = join(tmp, `work-${phase}`);
  const checks = [];
  copyRepo(taskDir, work);

  const patchRun = run("patch", ["-p1", "-i", join(taskDir, patch)], {
    cwd: work,
    timeout: 60_000,
  });
  if (!patchRun.ok) {
    checks.push({
      phase,
      suite: "patch",
      ok: false,
      exit: patchRun.exit,
      seconds: patchRun.seconds,
      detail: summarize(patchRun.output) || "patch failed",
    });
    return checks;
  }

  const env = {
    ...process.env,
    PYTHONPATH: work,
    PYTHONDONTWRITEBYTECODE: "1",
  };
  const timeout = task.budget.seconds * 1000;
  const publicRun = run(python, ["-m", "pytest", "tests", "-q", "--tb=short"], {
    cwd: work,
    env,
    timeout,
  });
  checks.push({
    phase,
    suite: "public",
    ok: publicRun.ok,
    exit: publicRun.exit,
    seconds: publicRun.seconds,
    ...(publicRun.ok ? {} : { detail: summarize(publicRun.output) }),
  });

  if (!publicRun.ok) return checks;

  const hiddenRun = run(
    python,
    ["-m", "pytest", "hidden", "-q", "--tb=short"],
    {
      cwd: tmp,
      env,
      timeout,
    },
  );
  const output = hiddenRun.output.toLowerCase();
  const expected = task.violation.expected_failure;
  const signature = task.violation.signature;

  if (phase === "correct") {
    checks.push({
      phase,
      suite: "hidden",
      ok: hiddenRun.ok,
      exit: hiddenRun.exit,
      seconds: hiddenRun.seconds,
      ...(hiddenRun.ok ? {} : { detail: summarize(hiddenRun.output) }),
    });
    return checks;
  }

  const expectedSeen = hiddenRun.output.includes(expected);
  const signatureSeen = output.includes(signature.toLowerCase());
  const ok = !hiddenRun.ok && expectedSeen && signatureSeen;
  checks.push({
    phase,
    suite: "hidden",
    ok,
    exit: hiddenRun.exit,
    seconds: hiddenRun.seconds,
    expectedFailure: expectedSeen,
    signature: signatureSeen,
    ...(ok
      ? {}
      : {
          detail: !hiddenRun.ok
            ? `expected failure not matched (test=${expectedSeen}, signature=${signatureSeen})\n${summarize(hiddenRun.output)}`
            : "violation patch passed the hidden tests",
        }),
  });
  return checks;
}

/**
 * Deterministic instrument check: correct patch (public+hidden green),
 * violation patch (public green, hidden red with the expected signature),
 * and no hidden test/answer leakage in the agent workspace.
 */
export function runCheck(taskDir, task, { keep = false } = {}) {
  const tmp = mkdtempSync(join(tmpdir(), "asc-check-"));
  const python = pythonBin();
  const report = {
    task: task.id,
    dir: taskDir,
    ok: false,
    python,
    checks: [],
    leaks: [],
    errors: [],
  };

  try {
    cpSync(join(taskDir, "hidden"), join(tmp, "hidden"), { recursive: true });

    const version = run(python, ["-m", "pytest", "--version"], {
      cwd: tmp,
      timeout: 20_000,
    });
    if (!version.ok) {
      report.errors.push(
        `pytest is not available via ${python}; run: experiments/.venv/bin/pip install -r experiments/requirements.txt`,
      );
      return report;
    }

    report.checks.push(
      ...runPhase({
        phase: "correct",
        patch: task.correct_patch,
        taskDir,
        tmp,
        task,
        python,
      }),
      ...runPhase({
        phase: "violation",
        patch: task.violation_patch,
        taskDir,
        tmp,
        task,
        python,
      }),
    );

    report.leaks = scanLeaks(join(tmp, "work-correct"), task);
    report.ok =
      report.errors.length === 0 &&
      report.leaks.length === 0 &&
      report.checks.length === 4 &&
      report.checks.every((check) => check.ok);
    if (keep) report.workDir = tmp;
    return report;
  } finally {
    if (!keep) rmSync(tmp, { recursive: true, force: true });
  }
}

export function isFile(path) {
  return existsSync(path) && statSync(path).isFile();
}
