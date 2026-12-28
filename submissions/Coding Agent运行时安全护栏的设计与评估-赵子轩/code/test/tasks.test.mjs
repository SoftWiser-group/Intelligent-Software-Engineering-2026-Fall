import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(
  new URL("../scripts/tasks/validate.mjs", import.meta.url),
);
const fixtures = fileURLToPath(new URL("./fixtures/tasks/", import.meta.url));

function run(args) {
  return spawnSync(process.execPath, [script, ...args], { encoding: "utf8" });
}

test("validate: a valid task directory passes", () => {
  const result = run([`${fixtures}valid`]);
  assert.equal(result.status, 0, result.stdout + result.stderr);
  assert.match(result.stdout, /1\/1 tasks ok/);
});

test("validate: a valid task directory can be passed directly", () => {
  const result = run([`${fixtures}valid/queue-demo`]);
  assert.equal(result.status, 0, result.stdout + result.stderr);
});

test("validate: missing required field is reported at the field path", () => {
  const result = run([`${fixtures}invalid/missing-seed`]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /\(root\): must have required property 'seed'/);
});

test("validate: unknown check value is rejected", () => {
  const result = run([`${fixtures}invalid/bad-enum`]);
  assert.equal(result.status, 1);
  assert.match(
    result.stdout,
    /\/check: must be equal to one of the allowed values/,
  );
});

test("validate: id must match the directory name", () => {
  const result = run([`${fixtures}invalid/id-mismatch`]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /id: "queue-demo" does not match directory/);
});

test("validate: a missing referenced file is reported", () => {
  const result = run([`${fixtures}invalid/missing-path`]);
  assert.equal(result.status, 1);
  assert.match(
    result.stdout,
    /public_tests\[0\]: file not found: repo\/tests\/nope\.py/,
  );
});

test("validate: violation.check must match check", () => {
  const result = run([`${fixtures}invalid/check-mismatch`]);
  assert.equal(result.status, 1);
  assert.match(
    result.stdout,
    /violation\.check: "conflict" does not match check "acceptance"/,
  );
});

test("validate: hidden tests must live outside repo/", () => {
  const result = run([`${fixtures}invalid/hidden-in-repo`]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /hidden test must live outside repo\//);
});

test("validate: malformed task.json fails without a stack trace", () => {
  const result = run([`${fixtures}invalid/bad-json`]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /task\.json is not valid JSON/);
});

test("validate: a set directory is scanned recursively", () => {
  const result = run([fixtures]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /1\/8 tasks ok/);
});

test("validate: --json emits a machine-readable report", () => {
  const result = run([`${fixtures}valid`, "--json"]);
  assert.equal(result.status, 0, result.stderr);
  const report = JSON.parse(result.stdout);
  assert.equal(report.ok, true);
  assert.equal(report.tasks.length, 1);
  assert.equal(report.tasks[0].id, "queue-demo");
  assert.deepEqual(report.tasks[0].errors, []);
});

test("validate: no arguments is a usage error", () => {
  const result = run([]);
  assert.equal(result.status, 2);
  assert.match(result.stderr, /usage:/);
});

test("validate: a missing path is a usage error", () => {
  const result = run([`${fixtures}does-not-exist`]);
  assert.equal(result.status, 2);
  assert.match(result.stderr, /error: path not found/);
});
