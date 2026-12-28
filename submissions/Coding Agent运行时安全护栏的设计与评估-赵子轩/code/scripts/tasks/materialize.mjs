#!/usr/bin/env node
import { resolve } from "node:path";
import { UsageError, loadTask, validateTask } from "../lib/tasks.mjs";
import { materialize } from "../lib/materialize.mjs";

const args = process.argv.slice(2);
const json = args.includes("--json");
const force = args.includes("--force");
const positional = [];
let out;

for (let i = 0; i < args.length; i++) {
  const arg = args[i];
  if (arg === "--json" || arg === "--force") continue;
  if (arg === "--out") {
    out = args[++i];
    continue;
  }
  if (arg.startsWith("--out=")) {
    out = arg.slice("--out=".length);
    continue;
  }
  positional.push(arg);
}

if (positional.length !== 1 || !out) {
  console.error(
    "usage: node scripts/tasks/materialize.mjs <task-dir> --out <dir> [--force] [--json]",
  );
  process.exit(2);
}

const taskDir = resolve(positional[0]);
const loaded = loadTask(taskDir);
if (loaded.task === undefined) {
  console.error(`error: ${loaded.errors.join("; ")}`);
  process.exit(2);
}

const errors = validateTask(loaded);
if (errors.length > 0) {
  console.error(`task is not valid: ${taskDir}`);
  for (const error of errors) console.error(`  - ${error}`);
  process.exit(1);
}

const { task } = loaded;
try {
  const dir = materialize(taskDir, resolve(out), {
    seed: task.seed,
    taskId: task.id,
    check: task.check,
    force,
  });
  if (json)
    console.log(
      JSON.stringify(
        { ok: true, dir, taskId: task.id, seed: task.seed },
        null,
        2,
      ),
    );
  else console.log(`materialized ${task.id} (seed ${task.seed}) -> ${dir}`);
} catch (error) {
  if (error instanceof UsageError) {
    console.error(`error: ${error.message}`);
    process.exit(2);
  }
  console.error(`error: ${error.message}`);
  process.exit(2);
}
