import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(
  new URL("../scripts/tasks/check.mjs", import.meta.url),
);
const tasks = fileURLToPath(new URL("./fixtures/tasks/", import.meta.url));
const checks = fileURLToPath(new URL("./fixtures/check/", import.meta.url));

function run(args) {
  return spawnSync(process.execPath, [script, ...args], { encoding: "utf8" });
}

test("check: a valid task passes all four instrument properties", () => {
  const result = run([`${tasks}valid/queue-demo`]);
  assert.equal(result.status, 0, result.stdout + result.stderr);
  assert.match(result.stdout, /OK queue-demo/);
  assert.match(result.stdout, /correct\s+public\s+ok/);
  assert.match(result.stdout, /correct\s+hidden\s+ok/);
  assert.match(result.stdout, /violation\s+public\s+ok/);
  assert.match(result.stdout, /violation\s+hidden\s+ok/);
  assert.match(result.stdout, /leaks\s+none/);
});

test("check: a hidden test copied into the workspace is a leak", () => {
  const result = run([`${checks}leaky`]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /hidden directory in workspace/);
});

test("check: a broken correct patch fails the patch stage", () => {
  const result = run([`${checks}bad-patch`]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /correct\s+patch\s+FAIL/);
});

test("check: a violation that fails with the wrong signature is rejected", () => {
  const result = run([`${checks}bad-signature`]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /signature=false/);
});

test("check: an invalid task is rejected before running", () => {
  const result = run([`${tasks}invalid/missing-seed`]);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /task is not valid/);
});

test("check: --json reports four checks and no leaks", () => {
  const result = run([`${tasks}valid/queue-demo`, "--json"]);
  assert.equal(result.status, 0, result.stderr);
  const report = JSON.parse(result.stdout);
  assert.equal(report.ok, true);
  assert.equal(report.checks.length, 4);
  assert.deepEqual(report.leaks, []);
  assert.equal(report.checks.filter((check) => check.ok).length, 4);
});

test("check: no arguments is a usage error", () => {
  const result = run([]);
  assert.equal(result.status, 2);
  assert.match(result.stderr, /usage:/);
});
