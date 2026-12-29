#!/usr/bin/env node
// run.mjs — v3 实验的运行器：prepare → (agent 跑) → freeze → evaluate → gate
//
// 相比 v2 的 experiment.mjs，三处关键改动：
//   1. 检查点冻结改用 git tag（原子、不打断 agent、不需要停服务）
//   2. 验收在**离线 worktree** 上跑（用独立端口），可以在 agent 继续工作时评估 T1
//   3. 验收后直接接 score.mjs，产出 scores.json 而不是只数通过项
//
// 用法：
//   node run.mjs prepare  S1
//   node run.mjs freeze   S1 t1
//   node run.mjs evaluate S1 t1
//   node run.mjs gate     S1 V1 t1
//   node run.mjs list
//
// 目录：
//   E:\Repo\agent-exp\runs\<runId>\ws              当前唯一的工作区
//   E:\Repo\agent-exp\runs\<runId>\eval-<cp>\      该检查点的离线评估副本（可删）
//   E:\Repo\agent-exp\runs\<runId>\<cp>.robustness.json   ← 人工放
//   E:\Repo\agent-exp\runs\<runId>\<cp>.takeover.json     ← 人工放
//   E:\Repo\agent-exp\archive\<runId>.zip

import { spawn, spawnSync } from "node:child_process";
import { readFile, writeFile, mkdir, rm, cp as copyDir } from "node:fs/promises";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { join, dirname } from "node:path";

const ROOT = process.env.EXP_ROOT || "E:\\Repo\\agent-exp";
const SHARED = join(ROOT, "shared");
const V3 = join(ROOT, "v3");
const RUNS = join(ROOT, "runs");
const ARCHIVE = join(ROOT, "archive");
const BASELINE = join(SHARED, "baseline");
const ACCEPT = join(SHARED, "acceptance", "run.mjs");
const SCORE = join(V3, "eval", "score.mjs");
const GATE = join(V3, "eval", "gate.mjs");

const EVAL_PORT = 5181;
const NODE = process.execPath;

// 交错跑：两臂轮流，别连着跑同一臂
const PLAN = {
  S1: { arm: "spec", repeat: 1, order: 1 },
  V1: { arm: "vibe", repeat: 1, order: 2 },
  V2: { arm: "vibe", repeat: 2, order: 3 },
  S2: { arm: "spec", repeat: 2, order: 4 },
};
const CP = ["t1", "t2", "t3"];

const argv = process.argv.slice(2);
const [cmd, runId, cp] = argv;
const plan = PLAN[runId];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const sh = (c, a, o = {}) => spawnSync(c, a, { encoding: "utf8", ...o });
const wsOf = (id) => join(RUNS, id, "ws");

function usage() {
  console.error(`用法:
  node run.mjs prepare  <${Object.keys(PLAN).join("|")}>
  node run.mjs freeze   <runId> <${CP.join("|")}>
  node run.mjs evaluate <runId> <${CP.join("|")}>
  node run.mjs gate     <specRunId> <vibeRunId> <${CP.join("|")}>
  node run.mjs list`);
  process.exit(2);
}

async function sha256(p) {
  return createHash("sha256").update(await readFile(p)).digest("hex");
}

function git(cwd, args) {
  const r = sh("git", ["-C", cwd, ...args]);
  if (r.status !== 0 && !args.includes("-q")) console.error(`[git] ${args.join(" ")} -> ${r.status}: ${r.stderr?.trim()}`);
  return (r.stdout || "").trim();
}

// ---------------------------------------------------------------- prepare
async function prepare() {
  if (!plan) usage();

  // 硬规矩：默认任何时刻只有一个活跃工作区（防止后跑的偷看前面跑的代码）。
  // 并行轮（两臂同时开跑）需要显式 --parallel：两臂各一份 ws，互不可见，
  // 且**评估放在两边都停手之后**，避免 GPU 争用污染 F4。
  if (!argv.includes("--parallel") && existsSync(RUNS)) {
    for (const d of readdirSync(RUNS)) {
      if (existsSync(join(RUNS, d, "ws"))) {
        console.error(`⚠ ${join(RUNS, d, "ws")} 还在。先 evaluate/freeze，或手动移走后才能 prepare 下一跑。`);
        process.exit(2);
      }
    }
  }

  const ws = wsOf(runId);
  await mkdir(RUNS, { recursive: true });
  await mkdir(ARCHIVE, { recursive: true });

  console.log(`[prepare] 拷贝 baseline -> ${ws}`);
  sh("robocopy", [BASELINE, ws, "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP"]);

  await copyDir(join(V3, "BRIEF.md"), join(ws, "BRIEF.md"));

  const promptFile = join(V3, "prompts", plan.arm === "spec" ? "SPEC.md" : "VIBE.md");
  const prompt = (await readFile(promptFile, "utf8")).replaceAll("<CWD>", ws);
  await writeFile(join(RUNS, runId, "PROMPT.txt"), prompt, "utf8");

  // 场景与服务器不入库（体积），评估时用 junction 挂回去
  await writeFile(join(ws, ".gitignore"), "node_modules/\n*.ply\n", "utf8");
  git(ws, ["init", "-q"]);
  git(ws, ["add", "-A"]);
  git(ws, ["-c", "user.email=exp@local", "-c", "user.name=exp", "commit", "-qm", "baseline"]);
  git(ws, ["tag", "baseline"]);

  const scenes = {};
  for (const n of ["gallery.ply", "rings.ply"]) scenes[n] = await sha256(join(ws, "public", "scenes", n));
  await writeFile(join(RUNS, runId, "expected.json"), JSON.stringify({
    runId, arm: plan.arm, scenes, serverSha: await sha256(join(ws, "server.mjs")),
    baselineSha: git(ws, ["rev-parse", "--short", "baseline"]),
  }, null, 2), "utf8");

  console.log(`\n=== ${runId} (${plan.arm}, 第 ${plan.order} 跑) 已就绪 ===`);
  console.log(`cwd    : ${ws}`);
  console.log(`prompt : ${join(RUNS, runId, "PROMPT.txt")}  ← 全文粘进新会话，一个字不加`);
  console.log(`\n下一步：新会话 cwd = 上面的 cwd；20/60/180 分钟时分别执行 freeze ${runId} t1|t2|t3`);
}

// ---------------------------------------------------------------- freeze
async function freeze() {
  if (!plan || !CP.includes(cp)) usage();
  const ws = wsOf(runId);
  if (!existsSync(ws)) { console.error(`找不到 ${ws}，先 prepare`); process.exit(2); }

  git(ws, ["add", "-A"]);
  const st = git(ws, ["diff", "--cached", "--shortstat"]);
  git(ws, ["-c", "user.email=exp@local", "-c", "user.name=exp", "commit", "-q", "--allow-empty", "-m", `checkpoint ${cp}`]);
  const tagExists = git(ws, ["tag", "-l", cp]);
  if (tagExists) git(ws, ["tag", "-f", cp]);
  else git(ws, ["tag", cp]);

  const head = git(ws, ["rev-parse", "--short", cp]);
  console.log(`[freeze] ${runId}/${cp} -> ${head}${st ? `  (${st})` : ""}`);
  console.log(`  评估：node run.mjs evaluate ${runId} ${cp}`);
}

// ---------------------------------------------------------------- evaluate
async function waitHttp(url, ms) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    try { const r = await fetch(url, { signal: AbortSignal.timeout(2000) }); if (r.status < 500) return true; } catch { /* not up */ }
    await sleep(400);
  }
  return false;
}

async function evaluate() {
  if (!plan || !CP.includes(cp)) usage();
  const ws = wsOf(runId);
  if (!existsSync(ws)) { console.error(`找不到 ${ws}`); process.exit(2); }
  if (!git(ws, ["tag", "-l", cp])) { console.error(`没有 tag ${cp}，先 freeze`); process.exit(2); }

  const dir = join(RUNS, runId, `eval-${cp}`);
  await rm(dir, { recursive: true, force: true });
  await mkdir(dirname(dir), { recursive: true });

  console.log(`[evaluate] worktree ${cp} -> ${dir}`);
  const w = sh("git", ["-C", ws, "worktree", "add", "--force", dir, cp]);
  if (w.status !== 0) { console.error(w.stderr); process.exit(2); }

  // 挂回 node_modules 与场景（不入库，但有 junction 就在）
  sh("cmd.exe", ["/c", "mklink", "/J", join(dir, "node_modules"), join(ws, "node_modules")]);
  sh("cmd.exe", ["/c", "mklink", "/J", join(dir, "public", "scenes"), join(ws, "public", "scenes")]);

  // 起服务器（独立端口，避免和任何在跑的东西撞）
  const proc = spawn(NODE, [join(dir, "server.mjs")], {
    cwd: dir, env: { ...process.env, PORT: String(EVAL_PORT) }, stdio: "ignore", windowsHide: true,
  });
  const url = `http://127.0.0.1:${EVAL_PORT}/`;
  const up = await waitHttp(url, 20000);
  if (!up) console.error("[evaluate] 服务器 20s 未就绪，仍尝试验收");

  const accPath = join(RUNS, runId, `${cp}.acceptance.json`);
  console.log("[evaluate] 跑 17 项验收 ...");
  sh(NODE, [ACCEPT, "--url", url, "--out", accPath], { stdio: "inherit" });

  try { proc.kill(); } catch { /* ignore */ }
  sh("taskkill", ["/pid", String(proc.pid), "/T", "/F"]);

  const robPath = join(RUNS, runId, `${cp}.robustness.json`);
  const takPath = join(RUNS, runId, `${cp}.takeover.json`);
  const args = [
    SCORE, "--run", runId, "--arm", plan.arm, "--stage", cp.toUpperCase(),
    "--acceptance", accPath, "--out", join(RUNS, runId, `${cp}.scores.json`),
  ];
  if (existsSync(robPath)) args.push("--robustness", robPath);
  if (existsSync(takPath)) args.push("--takeover", takPath);
  console.log("[evaluate] 计分 ...");
  sh(NODE, args, { stdio: "inherit" });

  console.log(`\n[evaluate] 完成。评估副本保留在 ${dir}（可删）。`);
  console.log(`  注意：worktree 还登记在 git 里，清理用 git -C "${ws}" worktree remove "${dir}" --force`);
}

// ---------------------------------------------------------------- gate
async function gate() {
  const [specId, vibeId, cpArg] = [runId, cp, argv[3]];
  if (!specId || !vibeId || !CP.includes(cpArg)) usage();
  const out = join(RUNS, `GATE-${cpArg}.md`);
  sh(NODE, [
    GATE,
    "--spec", join(RUNS, specId, `${cpArg}.scores.json`),
    "--vibe", join(RUNS, vibeId, `${cpArg}.scores.json`),
    "--calibration", join(RUNS, "calibration.json"),
    "--out", out,
    "--json", join(RUNS, `GATE-${cpArg}.json`),
  ], { stdio: "inherit" });
  console.log(`\n[gate] 报告：${out}`);
}

async function list() {
  if (!existsSync(RUNS)) { console.log("还没有任何跑次。"); return; }
  for (const d of readdirSync(RUNS)) {
    const ws = join(RUNS, d, "ws");
    const tags = existsSync(ws) ? git(ws, ["tag", "-l"])?.split("\n").filter(Boolean).join(",") : "-";
    const scores = readdirSync(join(RUNS, d)).filter((f) => f.endsWith(".scores.json"));
    console.log(`${d.padEnd(4)} ws=${existsSync(ws) ? "live" : "frozen"}  tags=${tags}  scores=${scores.join(",") || "-"}`);
  }
}

const table = { prepare, freeze, evaluate, gate, list };
const fn = table[cmd];
if (!fn) usage();
fn().catch((e) => { console.error("ERROR:", e.message); process.exit(2); });
