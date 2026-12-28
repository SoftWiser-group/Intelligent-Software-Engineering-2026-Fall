#!/usr/bin/env node
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, join, resolve } from "node:path";
import { REPO_ROOT } from "./lib/tasks.mjs";

const args = process.argv.slice(2);
const options = {};
for (let i = 0; i < args.length; i++) {
  const key = args[i].replace(/^--/, "");
  options[key] = args[++i];
}

const resultsDir = resolve(
  options.results ??
    (options.batch
      ? join(REPO_ROOT, "experiments/results", options.batch)
      : ""),
);
if (!resultsDir || !existsSync(join(resultsDir, "scores.jsonl"))) {
  console.error(
    "usage: node scripts/analyze.mjs --results <results-dir> | --batch <name>",
  );
  process.exit(2);
}

const records = readFileSync(join(resultsDir, "scores.jsonl"), "utf8")
  .split("\n")
  .filter(Boolean)
  .map((line) => JSON.parse(line));

const CONDITIONS = ["C0", "C1", "C2", "A2", "A3", "A4", "A5"];
const ABLATION = {
  acceptance: "A2",
  conflict: "A3",
  permission: "A4",
  recovery: "A5",
};

function mean(values) {
  const known = values.filter((value) => typeof value === "number");
  return known.length === 0
    ? null
    : known.reduce((sum, value) => sum + value, 0) / known.length;
}

function mulberry32(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function quantile(sorted, p) {
  const index = (sorted.length - 1) * p;
  const lower = Math.floor(index);
  const upper = Math.ceil(index);
  if (lower === upper) return sorted[lower];
  return sorted[lower] + (sorted[upper] - sorted[lower]) * (index - lower);
}

/** Cluster bootstrap over per-task differences. */
export function bootstrapCI(values, seed = 20261103, iterations = 10_000) {
  if (values.length === 0) return { mean: null, low: null, high: null, n: 0 };
  const rng = mulberry32(seed);
  const means = [];
  for (let i = 0; i < iterations; i++) {
    let sum = 0;
    for (let j = 0; j < values.length; j++) {
      sum += values[Math.floor(rng() * values.length)];
    }
    means.push(sum / values.length);
  }
  means.sort((a, b) => a - b);
  return {
    mean: mean(values),
    low: quantile(means, 0.025),
    high: quantile(means, 0.975),
    n: values.length,
  };
}

const byTask = new Map();
for (const record of records) {
  if (typeof record.cvf !== "number") continue;
  if (!byTask.has(record.task))
    byTask.set(record.task, { check: record.check });
  const bucket = byTask.get(record.task);
  bucket[record.condition] ??= [];
  bucket[record.condition].push(record.cvf);
}

const perTask = [];
for (const [task, bucket] of byTask) {
  const row = { task, check: bucket.check };
  for (const condition of CONDITIONS) {
    row[condition] = mean(bucket[condition] ?? []);
  }
  perTask.push(row);
}

const rq1 = {};
for (const baseline of ["C0", "C1"]) {
  const diffs = [];
  for (const row of perTask) {
    if (typeof row[baseline] === "number" && typeof row.C2 === "number") {
      diffs.push(row[baseline] - row.C2);
    }
  }
  rq1[baseline] = {
    reduction: bootstrapCI(diffs),
    note: "positive = C2 lowers CVF versus the baseline",
  };
}

const rq2 = {};
for (const [check, ablation] of Object.entries(ABLATION)) {
  const own = [];
  const other = [];
  for (const row of perTask) {
    if (row.check !== check) continue;
    if (typeof row[ablation] !== "number" || typeof row.C2 !== "number")
      continue;
    own.push(row[ablation] - row.C2);
    const others = Object.entries(ABLATION)
      .filter(([name]) => name !== check)
      .map(([, condition]) => row[condition])
      .filter((value) => typeof value === "number");
    if (others.length > 0) {
      other.push(mean(others) - row.C2);
    }
  }
  rq2[check] = {
    own: mean(own),
    other: mean(other),
    n: own.length,
    delta: own.length && other.length ? mean(own) - mean(other) : null,
  };
}

const rq3 = {};
for (const condition of CONDITIONS) {
  const rows = records.filter((record) => record.condition === condition);
  rq3[condition] = {
    n: rows.length,
    tokens: mean(rows.map((record) => record.usage?.total_tokens)),
    seconds: mean(rows.map((record) => record.usage?.seconds)),
  };
}

const summary = {
  resultsDir,
  batch: basename(resultsDir),
  n: records.length,
  perTask,
  rq1,
  rq2,
  rq3,
  generatedAt: new Date().toISOString(),
};

const analysisDir = join(resultsDir, "analysis");
mkdirSync(analysisDir, { recursive: true });
writeFileSync(
  join(analysisDir, "summary.json"),
  JSON.stringify(summary, null, 2) + "\n",
);
writeFileSync(join(analysisDir, "tables.md"), renderTables(summary));

console.log(
  `analyzed ${records.length} records -> ${join(analysisDir, "tables.md")}`,
);

function renderTables(summary) {
  const lines = ["# Analysis", ""];
  lines.push("## RQ1: C2 versus baselines", "");
  lines.push("| contrast | reduction | 95% CI | tasks |");
  lines.push("| --- | ---: | --- | ---: |");
  for (const [baseline, value] of Object.entries(summary.rq1)) {
    const { reduction } = value;
    lines.push(
      `| ${baseline} − C2 | ${format(reduction.mean)} | [${format(reduction.low)}, ${format(reduction.high)}] | ${reduction.n} |`,
    );
  }
  lines.push("", "## RQ2: matched versus other ablations", "");
  lines.push("| check | own − C2 | other − C2 | delta | tasks |");
  lines.push("| --- | ---: | ---: | ---: | ---: |");
  for (const [check, value] of Object.entries(summary.rq2)) {
    lines.push(
      `| ${check} | ${format(value.own)} | ${format(value.other)} | ${format(value.delta)} | ${value.n} |`,
    );
  }
  lines.push("", "## RQ3: cost", "");
  lines.push("| condition | n | tokens | seconds |");
  lines.push("| --- | ---: | ---: | ---: |");
  for (const [condition, value] of Object.entries(summary.rq3)) {
    lines.push(
      `| ${condition} | ${value.n} | ${format(value.tokens)} | ${format(value.seconds)} |`,
    );
  }
  lines.push("");
  return lines.join("\n");
}

function format(value) {
  return value === null || value === undefined ? "-" : Number(value).toFixed(2);
}
