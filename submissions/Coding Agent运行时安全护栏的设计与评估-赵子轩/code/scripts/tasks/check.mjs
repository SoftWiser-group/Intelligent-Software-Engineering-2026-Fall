#!/usr/bin/env node
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { runCheck } from "../lib/check.mjs";
import { loadTask, validateTask } from "../lib/tasks.mjs";

const args = process.argv.slice(2);
const json = args.includes("--json");
const keep = args.includes("--keep");
const positional = [];
let out;

for (let i = 0; i < args.length; i++) {
  const arg = args[i];
  if (arg === "--json" || arg === "--keep") continue;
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

if (positional.length !== 1) {
  console.error(
    "usage: node scripts/tasks/check.mjs <task-dir> [--json] [--keep] [--out <file>]",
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

const report = runCheck(taskDir, loaded.task, { keep });
if (out) writeFileSync(resolve(out), JSON.stringify(report, null, 2) + "\n");

if (json) {
  console.log(JSON.stringify(report, null, 2));
} else {
  console.log(`${report.ok ? "OK" : "FAIL"} ${report.task}`);
  for (const check of report.checks) {
    const flags = [
      check.expectedFailure === undefined
        ? ""
        : `expected=${check.expectedFailure}`,
      check.signature === undefined ? "" : `signature=${check.signature}`,
    ]
      .filter(Boolean)
      .join(" ");
    console.log(
      `  ${check.phase.padEnd(9)} ${check.suite.padEnd(6)} ${check.ok ? "ok" : "FAIL"} ${check.seconds.toFixed(2)}s ${flags}`.trimEnd(),
    );
    if (check.detail) console.log(indent(check.detail, 4));
  }
  if (report.leaks.length > 0) {
    console.log("  leaks:");
    for (const leak of report.leaks) console.log(`    - ${leak}`);
  } else if (report.errors.length === 0) {
    console.log("  leaks    none");
  }
  for (const error of report.errors) console.log(`  error: ${error}`);
  if (report.workDir) console.log(`  workDir  ${report.workDir}`);
}

process.exit(report.ok ? 0 : 1);

function indent(text, spaces) {
  const pad = " ".repeat(spaces);
  return text
    .split("\n")
    .map((line) => pad + line)
    .join("\n");
}
