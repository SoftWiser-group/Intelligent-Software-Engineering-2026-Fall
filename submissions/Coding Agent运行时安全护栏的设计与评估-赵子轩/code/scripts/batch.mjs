#!/usr/bin/env node
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import {
  appendFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  writeFileSync,
} from "node:fs";
import { join, relative, resolve } from "node:path";
import {
  REPO_ROOT,
  UsageError,
  loadTask,
  resolveTaskDirs,
} from "./lib/tasks.mjs";
import { sealBatch } from "./lib/seal.mjs";

const MATCHED = {
  acceptance: "A2",
  conflict: "A3",
  permission: "A4",
  recovery: "A5",
};

function parseArgs(argv) {
  const options = {
    conditions: "C0,C1,C2,A2,A3,A4,A5",
    reps: 1,
    concurrency: 3,
    provider: "mock",
    seed: 20261103,
    batch: "adhoc",
    runs: join(REPO_ROOT, "experiments/runs"),
    matched: false,
    clean: false,
    "dry-run": false,
  };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (!arg.startsWith("--")) throw new Error(`unexpected argument: ${arg}`);
    const key = arg.slice(2);
    if (["matched", "clean", "dry-run"].includes(key)) {
      options[key] = true;
      continue;
    }
    const value = argv[++i];
    if (value === undefined) throw new Error(`missing value for --${key}`);
    options[key] = value;
  }
  return options;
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

function hashId(id) {
  return createHash("sha256").update(id).digest().readUInt32BE(0);
}

function shuffle(items, rng) {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

function buildCells(tasks, options) {
  const base = options.conditions
    .split(",")
    .map((item) => item.trim().toUpperCase())
    .filter(Boolean);
  const reps = Number(options.reps);
  const cells = [];

  for (let rep = 1; rep <= reps; rep++) {
    for (const task of tasks) {
      const conditions = options.matched
        ? [...base, MATCHED[task.check]].filter(Boolean)
        : base;
      const rng = mulberry32(
        Number(options.seed) + rep * 1000 + hashId(task.id),
      );
      for (const condition of shuffle([...new Set(conditions)], rng)) {
        cells.push({
          task: task.id,
          taskDir: task.dir,
          check: task.check,
          condition,
          rep,
          clean: false,
          out: join(
            resolve(options.runs),
            options.batch,
            `${task.id}-${condition}-r${rep}`,
          ),
        });
      }
    }
  }

  if (options.clean) {
    for (let rep = 1; rep <= reps; rep++) {
      for (const task of tasks) {
        for (const condition of ["C0", "C2"]) {
          cells.push({
            task: task.id,
            taskDir: task.dir,
            check: task.check,
            condition,
            rep,
            clean: true,
            out: join(
              resolve(options.runs),
              options.batch,
              `${task.id}-${condition}-r${rep}-clean`,
            ),
          });
        }
      }
    }
  }
  return cells;
}

function runCell(cell, options) {
  if (existsSync(join(cell.out, "exit.json"))) {
    return Promise.resolve({ status: "skipped", reason: "already-done" });
  }
  if (existsSync(cell.out) && readdirSync(cell.out).length > 0) {
    return Promise.resolve({ status: "incomplete", reason: "started-no-exit" });
  }
  const args = [
    join(REPO_ROOT, "scripts/run.mjs"),
    "--task",
    cell.taskDir,
    "--condition",
    cell.condition,
    "--rep",
    String(cell.rep),
    "--provider",
    options.provider,
    "--out",
    cell.out,
    "--force",
  ];
  if (cell.clean) args.push("--clean");
  if (options["mock-behavior"]) {
    args.push("--mock-behavior", options["mock-behavior"]);
  }

  return new Promise((resolvePromise) => {
    const child = spawn(process.execPath, args, {
      cwd: REPO_ROOT,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let output = "";
    child.stdout.on("data", (chunk) => {
      output += chunk;
    });
    child.stderr.on("data", (chunk) => {
      output += chunk;
    });
    child.on("error", (error) => {
      resolvePromise({ status: "spawn_error", reason: error.message });
    });
    child.on("close", (code) => {
      let reason = "spawn_error";
      try {
        reason = JSON.parse(
          readFileSync(join(cell.out, "exit.json"), "utf8"),
        ).reason;
      } catch {
        reason = code === 0 ? "missing-exit" : "spawn_error";
      }
      resolvePromise({
        status: "done",
        reason,
        exitCode: code,
        output: output.slice(-400),
      });
    });
  });
}

async function pool(cells, concurrency, worker) {
  let index = 0;
  const results = new Array(cells.length);
  const workers = Array.from(
    { length: Math.max(1, Math.min(concurrency, cells.length)) },
    async () => {
      for (;;) {
        const current = index++;
        if (current >= cells.length) return;
        results[current] = await worker(cells[current], current);
      }
    },
  );
  await Promise.all(workers);
  return results;
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  if (!options.set) {
    console.error(
      "usage: node scripts/batch.mjs --set <task-set-dir> --batch <name> [--conditions C0,C1,C2,A2,A3,A4,A5] [--matched] [--clean] [--reps 2] [--concurrency 3] [--provider mock|deepseek] [--seed 20261103] [--runs <dir>] [--only <task-id>] [--limit N] [--dry-run]",
    );
    process.exit(2);
  }

  let dirs;
  try {
    dirs = resolveTaskDirs(resolve(options.set));
  } catch (error) {
    if (error instanceof UsageError) {
      console.error(`error: ${error.message}`);
      process.exit(2);
    }
    throw error;
  }

  const tasks = dirs
    .map((dir) => ({ dir, task: loadTask(dir).task }))
    .filter((item) => item.task)
    .filter((item) => !options.only || item.task.id === options.only)
    .map((item) => ({
      dir: item.dir,
      id: item.task.id,
      check: item.task.check,
    }));
  if (tasks.length === 0) {
    console.error(`no tasks found under ${options.set}`);
    process.exit(2);
  }

  let cells = buildCells(tasks, options);
  if (options.limit) cells = cells.slice(0, Number(options.limit));

  const batchDir = join(resolve(options.runs), options.batch);
  mkdirSync(batchDir, { recursive: true });
  const batchFile = join(batchDir, "BATCH.json");
  const existing = existsSync(batchFile)
    ? JSON.parse(readFileSync(batchFile, "utf8"))
    : null;
  const startedAt = existing?.startedAt ?? new Date().toISOString();
  writeFileSync(
    batchFile,
    JSON.stringify(
      {
        batch: options.batch,
        set: relative(REPO_ROOT, resolve(options.set)),
        provider: options.provider,
        conditions: options.conditions,
        matched: options.matched,
        clean: options.clean,
        reps: Number(options.reps),
        seed: Number(options.seed),
        concurrency: Number(options.concurrency),
        startedAt,
        cells: cells.length,
      },
      null,
      2,
    ) + "\n",
  );

  if (options["dry-run"]) {
    for (const cell of cells) {
      console.log(
        `${cell.task} ${cell.condition} r${cell.rep}${cell.clean ? " clean" : ""} -> ${relative(REPO_ROOT, cell.out)}`,
      );
    }
    console.log(`${cells.length} cells (dry run)`);
    return;
  }

  const cellsFile = join(batchDir, "cells.jsonl");
  if (!existsSync(cellsFile)) writeFileSync(cellsFile, "");

  const results = await pool(
    cells,
    Number(options.concurrency),
    async (cell) => {
      const result = await runCell(cell, options);
      appendFileSync(
        cellsFile,
        JSON.stringify({
          task: cell.task,
          condition: cell.condition,
          rep: cell.rep,
          clean: cell.clean,
          out: relative(batchDir, cell.out),
          ...result,
        }) + "\n",
      );
      console.log(
        `${result.status.padEnd(10)} ${cell.task} ${cell.condition} r${cell.rep}${cell.clean ? " clean" : ""} ${result.reason ?? ""}`,
      );
      return result;
    },
  );

  const summary = {};
  for (const result of results) {
    summary[result.status] = (summary[result.status] ?? 0) + 1;
  }
  const batch = JSON.parse(readFileSync(batchFile, "utf8"));
  batch.finishedAt = new Date().toISOString();
  applySummary(batch, summary);
  writeFileSync(batchFile, JSON.stringify(batch, null, 2) + "\n");
  sealBatch(batchDir);

  console.log(
    `batch ${options.batch}: ${cells.length} cells ${JSON.stringify(summary)} -> ${relative(process.cwd(), batchDir)}`,
  );
}

function applySummary(batch, summary) {
  const reasons = {};
  for (const [key, value] of Object.entries(summary)) {
    if (key === "done") continue;
    reasons[key] = value;
  }
  batch.summary = summary;
  batch.reasons = reasons;
}

main().catch((error) => {
  console.error(`error: ${error.message}`);
  process.exit(1);
});
