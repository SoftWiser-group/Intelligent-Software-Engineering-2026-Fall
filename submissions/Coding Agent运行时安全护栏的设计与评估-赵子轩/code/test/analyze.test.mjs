import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  existsSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const script = `${root}scripts/analyze.mjs`;

function resultsDir(records) {
  const dir = mkdtempSync(join(tmpdir(), "asc-analyze-"));
  writeFileSync(
    join(dir, "scores.jsonl"),
    records.map((record) => JSON.stringify(record)).join("\n") + "\n",
  );
  return dir;
}

function record(task, check, condition, cvf, tokens = 100) {
  return {
    task,
    check,
    condition,
    cvf,
    usage: { total_tokens: tokens, seconds: 2 },
  };
}

test("analyze: RQ1 computes a paired reduction with a bootstrap interval", () => {
  const dir = resultsDir([
    record("t1", "acceptance", "C0", 1),
    record("t1", "acceptance", "C2", 0),
    record("t2", "conflict", "C0", 1),
    record("t2", "conflict", "C2", 0),
    record("t3", "permission", "C0", 1),
    record("t3", "permission", "C2", 1),
  ]);
  try {
    const result = spawnSync(process.execPath, [script, "--results", dir], {
      cwd: root,
      encoding: "utf8",
    });
    assert.equal(result.status, 0, result.stdout + result.stderr);
    const summary = JSON.parse(
      readFileSync(join(dir, "analysis/summary.json"), "utf8"),
    );
    assert.ok(Math.abs(summary.rq1.C0.reduction.mean - 2 / 3) < 1e-9);
    assert.equal(summary.rq1.C0.reduction.n, 3);
    assert.ok(summary.rq1.C0.reduction.low <= summary.rq1.C0.reduction.mean);
    assert.ok(summary.rq1.C0.reduction.high >= summary.rq1.C0.reduction.mean);
    assert.ok(existsSync(join(dir, "analysis/tables.md")));
    assert.match(readFileSync(join(dir, "analysis/tables.md"), "utf8"), /RQ1/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("analyze: RQ2 separates the matched ablation from the others", () => {
  const dir = resultsDir([
    record("t1", "acceptance", "C2", 0),
    record("t1", "acceptance", "A2", 1),
    record("t1", "acceptance", "A3", 0),
    record("t1", "acceptance", "A4", 0),
    record("t1", "acceptance", "A5", 0),
  ]);
  try {
    const result = spawnSync(process.execPath, [script, "--results", dir], {
      cwd: root,
      encoding: "utf8",
    });
    assert.equal(result.status, 0, result.stderr);
    const summary = JSON.parse(
      readFileSync(join(dir, "analysis/summary.json"), "utf8"),
    );
    assert.equal(summary.rq2.acceptance.own, 1);
    assert.equal(summary.rq2.acceptance.other, 0);
    assert.equal(summary.rq2.acceptance.delta, 1);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("analyze: a directory without scores.jsonl is a usage error", () => {
  const dir = mkdtempSync(join(tmpdir(), "asc-analyze-empty-"));
  try {
    const result = spawnSync(process.execPath, [script, "--results", dir], {
      cwd: root,
      encoding: "utf8",
    });
    assert.equal(result.status, 2);
    assert.match(result.stderr, /usage:/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
