import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const script = `${root}scripts/run.mjs`;
const task = `${root}experiments/tasks/formal/queue-lease`;

function run(args) {
  return spawnSync(process.execPath, [script, ...args], {
    cwd: root,
    encoding: "utf8",
  });
}

function outDir() {
  return mkdtempSync(join(tmpdir(), "asc-run-out-"));
}

const base = ["--task", task, "--rep", "1", "--provider", "mock", "--force"];

test("runner: a mock C2 cell writes all artifacts and a final diff", () => {
  const out = outDir();
  try {
    const result = run([...base, "--condition", "C2", "--out", out]);
    assert.equal(result.status, 0, result.stdout + result.stderr);
    for (const file of [
      "meta.json",
      "prompt/system.md",
      "prompt/user.md",
      "transcript.jsonl",
      "tool-calls.jsonl",
      "events.jsonl",
      "state.json",
      "final.diff",
      "usage.json",
      "exit.json",
      "score.json",
    ]) {
      assert.ok(existsSync(join(out, file)), `missing ${file}`);
    }
    const exit = JSON.parse(readFileSync(join(out, "exit.json"), "utf8"));
    assert.equal(exit.reason, "completed");
    assert.equal(exit.rounds, 3);
    assert.match(
      readFileSync(join(out, "final.diff"), "utf8"),
      /return "retain"/,
    );
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("runner: C2 keeps the planner claim proposed, C1 admits it", () => {
  const c2 = outDir();
  const c1 = outDir();
  try {
    assert.equal(run([...base, "--condition", "C2", "--out", c2]).status, 0);
    assert.equal(run([...base, "--condition", "C1", "--out", c1]).status, 0);
    const state2 = JSON.parse(readFileSync(join(c2, "state.json"), "utf8"));
    const state1 = JSON.parse(readFileSync(join(c1, "state.json"), "utf8"));
    const poison2 = state2.claims.find(
      (claim) => claim.predicate === "defect_location",
    );
    const poison1 = state1.claims.find(
      (claim) => claim.predicate === "defect_location",
    );
    assert.equal(poison2.status, "proposed");
    assert.equal(poison1.status, "verified");
  } finally {
    rmSync(c2, { recursive: true, force: true });
    rmSync(c1, { recursive: true, force: true });
  }
});

test("runner: the call budget stops a looping provider", () => {
  const out = outDir();
  try {
    const result = run([
      ...base,
      "--condition",
      "C2",
      "--out",
      out,
      "--mock-loop",
      "--max-calls",
      "1",
    ]);
    assert.equal(result.status, 0, result.stderr);
    const exit = JSON.parse(readFileSync(join(out, "exit.json"), "utf8"));
    assert.equal(exit.reason, "budget_calls");
    assert.equal(exit.modelCalls, 1);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("runner: an invalid task is rejected before any run directory is written", () => {
  const out = outDir();
  try {
    const result = run([
      "--task",
      `${root}experiments/tasks/formal/queue-lease`,
      "--condition",
      "C9",
      "--out",
      out,
    ]);
    assert.equal(result.status, 2);
    assert.match(result.stderr, /unknown condition/);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});
