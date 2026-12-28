import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  appendFileSync,
  existsSync,
  mkdtempSync,
  readFileSync,
  rmSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const batchScript = `${root}scripts/batch.mjs`;
const verifyScript = `${root}scripts/verify.mjs`;
const taskSet = `${root}experiments/tasks/formal`;

function batch(runs) {
  return spawnSync(
    process.execPath,
    [
      batchScript,
      "--set",
      taskSet,
      "--runs",
      runs,
      "--batch",
      "b1",
      "--conditions",
      "C0,C2",
      "--reps",
      "1",
      "--concurrency",
      "2",
      "--provider",
      "mock",
      "--only",
      "queue-lease",
    ],
    { cwd: root, encoding: "utf8" },
  );
}

function verify(batchDir) {
  return spawnSync(process.execPath, [verifyScript, batchDir], {
    cwd: root,
    encoding: "utf8",
  });
}

function runsDir() {
  return mkdtempSync(join(tmpdir(), "asc-batch-"));
}

test("batch: runs two cells, writes BATCH/cells/SEAL, verify passes", () => {
  const runs = runsDir();
  try {
    const result = batch(runs);
    assert.equal(result.status, 0, result.stdout + result.stderr);
    const batchDir = join(runs, "b1");
    assert.ok(existsSync(join(batchDir, "BATCH.json")));
    assert.ok(existsSync(join(batchDir, "SEAL.json")));
    const meta = JSON.parse(readFileSync(join(batchDir, "BATCH.json"), "utf8"));
    assert.equal(meta.cells, 2);
    assert.equal(meta.summary.done, 2);
    const cells = readFileSync(join(batchDir, "cells.jsonl"), "utf8")
      .trim()
      .split("\n");
    assert.equal(cells.length, 2);

    const checked = verify(batchDir);
    assert.equal(checked.status, 0, checked.stdout + checked.stderr);
    assert.match(checked.stdout, /2[0-9] files match SEAL\.json/);
  } finally {
    rmSync(runs, { recursive: true, force: true });
  }
});

test("batch: a second pass skips finished cells and keeps the seal valid", () => {
  const runs = runsDir();
  try {
    assert.equal(batch(runs).status, 0);
    const second = batch(runs);
    assert.equal(second.status, 0, second.stderr);
    assert.match(second.stdout, /skipped\s+queue-lease/);
    const batchDir = join(runs, "b1");
    assert.equal(
      readFileSync(join(batchDir, "cells.jsonl"), "utf8").trim().split("\n")
        .length,
      4,
    );
    assert.equal(verify(batchDir).status, 0);
  } finally {
    rmSync(runs, { recursive: true, force: true });
  }
});

test("batch: verify detects a changed artifact", () => {
  const runs = runsDir();
  try {
    assert.equal(batch(runs).status, 0);
    const batchDir = join(runs, "b1");
    appendFileSync(join(batchDir, "queue-lease-C2-r1", "meta.json"), "\n");
    const checked = verify(batchDir);
    assert.equal(checked.status, 1);
    assert.match(checked.stdout, /changed: queue-lease-C2-r1\/meta\.json/);
  } finally {
    rmSync(runs, { recursive: true, force: true });
  }
});

test("batch: an unknown task set is a usage error", () => {
  const runs = runsDir();
  try {
    const result = spawnSync(
      process.execPath,
      [batchScript, "--set", `${root}experiments/tasks/nope`, "--runs", runs],
      { cwd: root, encoding: "utf8" },
    );
    assert.equal(result.status, 2);
  } finally {
    rmSync(runs, { recursive: true, force: true });
  }
});
