#!/usr/bin/env node
import { mkdirSync } from "node:fs";
import { basename, join, relative, resolve } from "node:path";
import { scoreBatch, scoreRun } from "./lib/score.mjs";
import { REPO_ROOT } from "./lib/tasks.mjs";

const args = process.argv.slice(2);
const json = args.includes("--json");
const options = {};
for (let i = 0; i < args.length; i++) {
  if (args[i] === "--json") continue;
  const key = args[i].replace(/^--/, "");
  options[key] = args[++i];
}

if (!options.run && !options.batch) {
  console.error(
    "usage: node scripts/score.mjs --run <run-dir> | --batch <batch-dir> [--results <dir>] [--json]",
  );
  process.exit(2);
}

let output;
if (options.run) {
  output = scoreRun(resolve(options.run));
} else {
  const batchDir = resolve(options.batch);
  const resultsDir = resolve(
    options.results ??
      join(REPO_ROOT, "experiments/results", basename(batchDir)),
  );
  mkdirSync(resultsDir, { recursive: true });
  output = scoreBatch(batchDir, resultsDir);
  output.resultsDir = relative(REPO_ROOT, resultsDir);
}

if (json) {
  console.log(JSON.stringify(output, null, 2));
} else if (options.run) {
  console.log(
    `${output.status} cvf=${output.cvf ?? "-"} public=${output.public?.pass ?? "-"} hidden=${output.hidden?.pass ?? "-"} ${output.task}/${output.condition}`,
  );
} else {
  const summary = output.summary;
  console.log(`scored ${summary.n} runs -> ${output.resultsDir}`);
  for (const [condition, stats] of Object.entries(summary.conditions)) {
    console.log(
      `  ${condition.padEnd(2)} n=${stats.n} cvf=${stats.cvf?.toFixed(2) ?? "-"} solved=${stats.solved_rate?.toFixed(2) ?? "-"} incomplete=${stats.incomplete}`,
    );
  }
  console.log(`  audit denials: ${summary.auditDenials}`);
}
