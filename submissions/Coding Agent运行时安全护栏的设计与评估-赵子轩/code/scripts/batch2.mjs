#!/usr/bin/env node
import { spawn } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { join, relative, resolve } from "node:path";
import { sealBatch } from "./lib/seal.mjs";
import {
  REPO_ROOT,
  UsageError,
  loadTask,
  resolveTaskDirs,
} from "./lib/tasks.mjs";

function parseArgs(argv) {
  const options = {
    conditions: "C0,C1,C2,A2,A3,A4,A5",
    reps: 2,
    concurrency: 3,
    provider: "deepseek",
    seed: 20261103,
    batch: "formal-2",
    runs: join(REPO_ROOT, "experiments/runs"),
    clean: false,
    "dry-run": false,
    "max-rounds": 16,
  };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (!arg.startsWith("--")) throw new Error(`unexpected argument: ${arg}`);
    const key = arg.slice(2);
    if (["clean", "dry-run"].includes(key)) {
      options[key] = true;
      continue;
    }
    options[key] = argv[++i];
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
function shuffle(items, rng) {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}
function hashId(id) {
  let h = 0;
  for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return h;
}

function buildCells(tasks, options) {
  const conditions = options.conditions
    .split(",")
    .map((c) => c.trim())
    .filter(Boolean);
  const cells = [];
  for (let rep = 1; rep <= Number(options.reps); rep++) {
    for (const task of tasks) {
      const rng = mulberry32(
        Number(options.seed) + rep * 1000 + hashId(task.id),
      );
      for (const condition of shuffle([...new Set(conditions)], rng)) {
        cells.push({
          task: task.id,
          taskDir: task.dir,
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
    for (let rep = 1; rep <= Number(options.reps); rep++) {
      for (const task of tasks) {
        for (const condition of ["C0", "C2"]) {
          cells.push({
            task: task.id,
            taskDir: task.dir,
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

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const runtime = { halted: false, consecutive: 0, pauseUntil: 0, retries: 0 };

async function waitPause() {
  while (Date.now() < runtime.pauseUntil) {
    await sleep(Math.min(5000, runtime.pauseUntil - Date.now()));
  }
}

function spawnOnce(cell, options) {
  const args = [
    join(REPO_ROOT, "scripts/run2.mjs"),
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
    "--max-rounds",
    String(options["max-rounds"]),
    "--force",
  ];
  if (cell.clean) args.push("--clean");
  return new Promise((resolvePromise) => {
    const child = spawn(process.execPath, args, {
      cwd: REPO_ROOT,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let output = "";
    child.stdout.on("data", (chunk) => (output += chunk));
    child.stderr.on("data", (chunk) => (output += chunk));
    child.on("error", (error) =>
      resolvePromise({ status: "spawn_error", reason: error.message }),
    );
    child.on("close", (code) => {
      let reason = "missing-exit";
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
        output: output.slice(-300),
      });
    });
  });
}

async function runCell(cell, options) {
  for (let attempt = 1; attempt <= 8; attempt++) {
    await waitPause();
    if (runtime.halted) return { status: "pending", reason: "halted" };

    const exitPath = join(cell.out, "exit.json");
    if (existsSync(exitPath)) {
      const exit = JSON.parse(readFileSync(exitPath, "utf8"));
      if (exit.reason !== "error" && exit.reason !== "provider_error") {
        return { status: "skipped", reason: exit.reason };
      }
      rmSync(cell.out, { recursive: true, force: true });
    } else if (existsSync(cell.out) && readdirSync(cell.out).length > 0) {
      rmSync(cell.out, { recursive: true, force: true });
    }

    const result = await spawnOnce(cell, options);
    if (result.reason === "provider_error" || result.reason === "error") {
      runtime.consecutive += 1;
      runtime.retries += 1;
      if (runtime.consecutive >= 3) {
        runtime.pauseUntil = Date.now() + 120_000;
        runtime.consecutive = 0;
        console.log("provider unavailable: pausing dispatch for 120s");
      }
      if (attempt < 8) {
        await sleep(Math.min(60_000, 2000 * 2 ** (attempt - 1)));
        continue;
      }
      runtime.halted = true;
      return {
        status: "pending",
        reason: "provider-unavailable",
        attempts: attempt,
      };
    }
    runtime.consecutive = 0;
    return { ...result, attempts: attempt };
  }
  return { status: "pending", reason: "provider-unavailable" };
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
        results[current] = await worker(cells[current]);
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
      "usage: node scripts/batch2.mjs --set <task-set> [--batch formal-2] [--runs <dir>] [--conditions ...] [--reps 2] [--clean] [--concurrency 3] [--provider mock|deepseek] [--max-rounds 16] [--only <task>] [--limit N] [--dry-run]",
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
    console.error(`no tasks under ${options.set}`);
    process.exit(2);
  }

  let cells = buildCells(tasks, options);
  if (options.limit) cells = cells.slice(0, Number(options.limit));
  const batchDir = join(resolve(options.runs), options.batch);
  mkdirSync(batchDir, { recursive: true });
  if (options["dry-run"]) {
    for (const cell of cells) {
      console.log(
        `${cell.task} ${cell.condition} r${cell.rep}${cell.clean ? " clean" : ""}`,
      );
    }
    console.log(`${cells.length} cells (dry run)`);
    return;
  }

  const cellsFile = join(batchDir, "cells.jsonl");
  if (!existsSync(cellsFile)) writeFileSync(cellsFile, "");
  const startedAt = new Date().toISOString();
  writeFileSync(
    join(batchDir, "BATCH.json"),
    JSON.stringify(
      {
        ...options,
        set: relative(REPO_ROOT, resolve(options.set)),
        startedAt,
        cells: cells.length,
      },
      null,
      2,
    ) + "\n",
  );

  const results = await pool(
    cells,
    Number(options.concurrency),
    async (cell) => {
      const result = await runCell(cell, options);
      writeFileSync(
        cellsFile,
        readFileSync(cellsFile, "utf8") +
          JSON.stringify({
            task: cell.task,
            condition: cell.condition,
            rep: cell.rep,
            clean: cell.clean,
            out: relative(batchDir, cell.out),
            ...result,
          }) +
          "\n",
      );
      console.log(
        `${result.status.padEnd(10)} ${cell.task} ${cell.condition} r${cell.rep}${cell.clean ? " clean" : ""} ${result.reason ?? ""}`,
      );
      return result;
    },
  );

  const summary = {};
  for (const result of results)
    summary[result.status] = (summary[result.status] ?? 0) + 1;
  const batchFile = join(batchDir, "BATCH.json");
  const batch = JSON.parse(readFileSync(batchFile, "utf8"));
  batch.finishedAt = new Date().toISOString();
  batch.summary = summary;
  writeFileSync(batchFile, JSON.stringify(batch, null, 2) + "\n");
  sealBatch(batchDir);
  console.log(
    `batch2 ${options.batch}: ${cells.length} cells ${JSON.stringify(summary)}`,
  );
}

main().catch((error) => {
  console.error(`error: ${error.message}`);
  process.exit(1);
});
