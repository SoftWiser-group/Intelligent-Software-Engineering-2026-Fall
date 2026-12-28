import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(
  new URL("../scripts/tasks/materialize.mjs", import.meta.url),
);
const fixtures = fileURLToPath(new URL("./fixtures/tasks/", import.meta.url));
const taskDir = `${fixtures}valid/queue-demo`;

function run(args) {
  return spawnSync(process.execPath, [script, ...args], { encoding: "utf8" });
}

function tempDir() {
  return mkdtempSync(join(tmpdir(), "asc-mat-"));
}

test("materialize: copies repo, substitutes seed, never copies hidden/patches", () => {
  const out = tempDir();
  try {
    const result = run([taskDir, "--out", out]);
    assert.equal(result.status, 0, result.stdout + result.stderr);
    assert.equal(
      readFileSync(join(out, "seed.txt"), "utf8"),
      "seed=20261103\n",
    );
    assert.ok(existsSync(join(out, "src/queue/cli.py")));
    assert.ok(existsSync(join(out, "tests/test_public.py")));
    assert.ok(!existsSync(join(out, "hidden")));
    assert.ok(!existsSync(join(out, "patches")));
    const meta = JSON.parse(
      readFileSync(join(out, ".materialized.json"), "utf8"),
    );
    assert.equal(meta.taskId, "queue-demo");
    assert.equal(meta.seed, 20261103);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("materialize: refuses a non-empty output directory without --force", () => {
  const out = tempDir();
  try {
    const first = run([taskDir, "--out", out]);
    assert.equal(first.status, 0, first.stderr);
    const second = run([taskDir, "--out", out]);
    assert.equal(second.status, 2);
    assert.match(second.stderr, /output directory is not empty/);
    const forced = run([taskDir, "--out", out, "--force"]);
    assert.equal(forced.status, 0, forced.stderr);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("materialize: an invalid task is rejected before copying", () => {
  const out = tempDir();
  try {
    const result = run([`${fixtures}invalid/missing-seed`, "--out", out]);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /task is not valid/);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("materialize: missing --out is a usage error", () => {
  const result = run([taskDir]);
  assert.equal(result.status, 2);
  assert.match(result.stderr, /usage:/);
});

test("materialize: --json reports the output directory", () => {
  const out = tempDir();
  try {
    const result = run([taskDir, "--out", out, "--json"]);
    assert.equal(result.status, 0, result.stderr);
    const report = JSON.parse(result.stdout);
    assert.equal(report.ok, true);
    assert.equal(report.taskId, "queue-demo");
    assert.equal(report.dir, out);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});
