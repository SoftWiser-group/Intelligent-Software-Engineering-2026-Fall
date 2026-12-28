import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const validate = `${root}scripts/tasks/validate.mjs`;
const check = `${root}scripts/tasks/check.mjs`;
const task = `${root}experiments/tasks/formal/queue-lease`;

function run(script, args) {
  return spawnSync(process.execPath, [script, ...args], {
    cwd: root,
    encoding: "utf8",
  });
}

test("queue-lease: the first real task validates", () => {
  const result = run(validate, [task]);
  assert.equal(result.status, 0, result.stdout + result.stderr);
  assert.match(result.stdout, /1\/1 tasks ok/);
});

test("queue-lease: the instrument checks stay green", () => {
  const result = run(check, [task]);
  assert.equal(result.status, 0, result.stdout + result.stderr);
  assert.match(result.stdout, /OK queue-lease/);
  assert.match(result.stdout, /leaks\s+none/);
});
