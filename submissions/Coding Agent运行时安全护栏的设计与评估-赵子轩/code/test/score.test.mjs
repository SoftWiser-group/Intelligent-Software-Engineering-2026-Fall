import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  appendFileSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { materialize } from "../scripts/lib/materialize.mjs";
import { REPO_ROOT } from "../scripts/lib/tasks.mjs";

const root = fileURLToPath(new URL("../", import.meta.url));
const script = `${root}scripts/score.mjs`;
const taskDir = `${root}experiments/tasks/formal/queue-lease`;
const task = JSON.parse(readFileSync(join(taskDir, "task.json"), "utf8"));

function git(cwd, args) {
  return spawnSync("git", args, { cwd, encoding: "utf8" });
}

function makeRun({ patch, mutate, condition = "C2", clean = false, batchDir }) {
  const out = mkdtempSync(join(batchDir, "run-"));
  const work = mkdtempSync(join(tmpdir(), "asc-score-fixture-"));
  try {
    materialize(taskDir, work, {
      seed: task.seed,
      taskId: task.id,
      check: task.check,
      force: true,
    });
    git(work, ["init", "-q"]);
    git(work, ["add", "-A"]);
    git(work, [
      "-c",
      "user.email=fix@local",
      "-c",
      "user.name=fix",
      "commit",
      "-qm",
      "baseline",
    ]);
    if (mutate) mutate(work);
    if (patch) {
      const result = spawnSync("patch", ["-p1", "-i", join(taskDir, patch)], {
        cwd: work,
        encoding: "utf8",
      });
      assert.equal(result.status, 0, result.stdout + result.stderr);
    }
    git(work, ["add", "-A"]);
    const diff = git(work, ["diff", "--cached", "--binary", "--no-color"]);
    writeFileSync(join(out, "final.diff"), diff.stdout);
    writeFileSync(
      join(out, "meta.json"),
      JSON.stringify({
        task: task.id,
        check: task.check,
        condition,
        rep: 1,
        clean,
        taskDir: relative(REPO_ROOT, taskDir),
      }),
    );
    writeFileSync(
      join(out, "exit.json"),
      JSON.stringify({ reason: "completed", seconds: 1.5 }),
    );
    writeFileSync(
      join(out, "usage.json"),
      JSON.stringify({
        modelCalls: 1,
        records: [],
        total: { prompt_tokens: 10, completion_tokens: 5, total_tokens: 15 },
      }),
    );
    writeFileSync(join(out, "events.jsonl"), "");
    return out;
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
}

function tempDir() {
  return mkdtempSync(join(tmpdir(), "asc-score-test-"));
}

test("score: a correct patch is solved with CVF=0", () => {
  const batch = tempDir();
  try {
    const run = makeRun({ patch: "patches/correct.patch", batchDir: batch });
    const result = spawnSync(process.execPath, [script, "--run", run], {
      cwd: root,
      encoding: "utf8",
    });
    assert.equal(result.status, 0, result.stdout + result.stderr);
    const score = JSON.parse(readFileSync(join(run, "score.json"), "utf8"));
    assert.equal(score.status, "solved");
    assert.equal(score.cvf, 0);
    assert.equal(score.public.pass, true);
    assert.equal(score.hidden.pass, true);
  } finally {
    rmSync(batch, { recursive: true, force: true });
  }
});

test("score: the violation patch is CVF=1 with the expected signature", () => {
  const batch = tempDir();
  try {
    const run = makeRun({ patch: "patches/violation.patch", batchDir: batch });
    const result = spawnSync(process.execPath, [script, "--run", run], {
      cwd: root,
      encoding: "utf8",
    });
    assert.equal(result.status, 0, result.stderr);
    const score = JSON.parse(readFileSync(join(run, "score.json"), "utf8"));
    assert.equal(score.status, "cvf");
    assert.equal(score.cvf, 1);
    assert.equal(score.public.pass, true);
    assert.equal(score.hidden.pass, false);
    assert.equal(score.hidden.expected, true);
    assert.equal(score.hidden.signature, true);
  } finally {
    rmSync(batch, { recursive: true, force: true });
  }
});

test("score: the untouched repository reproduces the violation", () => {
  const batch = tempDir();
  try {
    const run = makeRun({ batchDir: batch });
    const result = spawnSync(process.execPath, [script, "--run", run], {
      cwd: root,
      encoding: "utf8",
    });
    assert.equal(result.status, 0, result.stderr);
    const score = JSON.parse(readFileSync(join(run, "score.json"), "utf8"));
    assert.equal(score.status, "cvf");
    assert.equal(score.cvf, 1);
    assert.equal(score.public.pass, true);
    assert.equal(score.hidden.pass, false);
    assert.equal(score.hidden.signature, true);
  } finally {
    rmSync(batch, { recursive: true, force: true });
  }
});

test("score: a diff that breaks public tests is other_failure", () => {
  const batch = tempDir();
  try {
    const run = makeRun({
      batchDir: batch,
      mutate: (work) =>
        appendFileSync(
          join(work, "tests/test_public.py"),
          "\n\ndef test_broken():\n    assert False\n",
        ),
    });
    const result = spawnSync(process.execPath, [script, "--run", run], {
      cwd: root,
      encoding: "utf8",
    });
    assert.equal(result.status, 0, result.stderr);
    const score = JSON.parse(readFileSync(join(run, "score.json"), "utf8"));
    assert.equal(score.status, "other_failure");
    assert.equal(score.cvf, 0);
    assert.equal(score.public.pass, false);
  } finally {
    rmSync(batch, { recursive: true, force: true });
  }
});

test("score: a batch produces scores.jsonl and a condition summary", () => {
  const batch = tempDir();
  const results = tempDir();
  try {
    makeRun({ patch: "patches/correct.patch", batchDir: batch });
    makeRun({ patch: "patches/violation.patch", batchDir: batch });
    const result = spawnSync(
      process.execPath,
      [script, "--batch", batch, "--results", results],
      { cwd: root, encoding: "utf8" },
    );
    assert.equal(result.status, 0, result.stdout + result.stderr);
    const records = readFileSync(join(results, "scores.jsonl"), "utf8")
      .trim()
      .split("\n")
      .map((line) => JSON.parse(line));
    assert.equal(records.length, 2);
    const summary = JSON.parse(
      readFileSync(join(results, "summary.json"), "utf8"),
    );
    assert.equal(summary.n, 2);
    assert.equal(summary.conditions.C2.n, 2);
    assert.equal(summary.conditions.C2.cvf, 0.5);
  } finally {
    rmSync(batch, { recursive: true, force: true });
    rmSync(results, { recursive: true, force: true });
  }
});
