#!/usr/bin/env node
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { REPO_ROOT } from "./lib/tasks.mjs";

const MANIFEST = join(REPO_ROOT, "experiments/protocol-v3.json");
const SET = join(REPO_ROOT, "experiments/tasks/v3");
const FILES = [
  "scripts/run2.mjs",
  "scripts/batch2.mjs",
  "scripts/score2.mjs",
  "scripts/lib/conditions.mjs",
  "scripts/lib/materialize.mjs",
  "scripts/lib/prompt.mjs",
  "scripts/lib/provider.mjs",
  "scripts/lib/seal.mjs",
  "scripts/lib/tasks.mjs",
  "scripts/lib/tools.mjs",
  "experiments/prompts",
];
const hash = (p) => createHash("sha256").update(readFileSync(p)).digest("hex");
function walk(dir, base, out = []) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) walk(p, base, out);
    else out.push(relative(base, p));
  }
  return out.sort();
}
function tree(dir) {
  const h = {};
  for (const rel of walk(dir, dir)) h[rel] = hash(join(dir, rel));
  return h;
}
function compute() {
  const tasks = {};
  for (const id of readdirSync(SET)) {
    const dir = join(SET, id);
    if (existsSync(join(dir, "task.json"))) tasks[id] = tree(dir);
  }
  const runner = {};
  for (const rel of FILES) {
    const p = join(REPO_ROOT, rel);
    if (existsSync(p) && !p.endsWith("prompts")) runner[rel] = hash(p);
  }
  runner["experiments/prompts"] = tree(join(REPO_ROOT, "experiments/prompts"));
  const data = { version: 3, tasks, runner };
  return {
    ...data,
    aggregate: createHash("sha256").update(JSON.stringify(data)).digest("hex"),
  };
}
const manifest = compute();
if (process.argv.includes("--verify")) {
  if (!existsSync(MANIFEST)) {
    console.error("no protocol-v3.json");
    process.exit(1);
  }
  const saved = JSON.parse(readFileSync(MANIFEST, "utf8")).aggregate;
  if (saved !== manifest.aggregate) {
    console.error("v3 manifest changed");
    process.exit(1);
  }
  console.log(
    `OK v3 manifest matches (${Object.keys(manifest.tasks).length} tasks)`,
  );
  process.exit(0);
}
writeFileSync(
  MANIFEST,
  JSON.stringify({ frozenAt: new Date().toISOString(), ...manifest }, null, 2) +
    "\n",
);
console.log(
  `froze v3: ${Object.keys(manifest.tasks).length} tasks, ${manifest.aggregate.slice(0, 12)}…`,
);
