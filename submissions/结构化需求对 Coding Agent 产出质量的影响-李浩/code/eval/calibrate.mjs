#!/usr/bin/env node
// calibrate.mjs — 生成闸门 P1 需要的仪器稳定性数据（PREREGISTRATION §5.2）。
//
// 做法：对**同一个冻结 commit** 连测两次，比较两次的 S 与各二级指标。
// 两次评估必须用同一份 worktree、同一台机器、同一浏览器版本。
//
// 用法:
//   node evaluate ... (第一遍)  -> 复制 scores.json 为 a.json
//   node evaluate ... (第二遍)  -> 复制 scores.json 为 b.json
//   node calibrate.mjs --a a.json --b b.json --out calibration.json

import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";

const argv = process.argv.slice(2);
const arg = (n, d = null) => { const i = argv.indexOf(`--${n}`); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };

const A = arg("a"), B = arg("b"), OUT = arg("out", "calibration.json");
if (!A || !B) {
  console.error("用法: node calibrate.mjs --a <scores.json> --b <scores.json> [--out calibration.json]");
  process.exit(2);
}

const load = async (p) => JSON.parse(await readFile(resolve(p), "utf8"));
const a = await load(A), b = await load(B);

if (a.arm !== b.arm) { console.error("[calibrate] 两次不是同一臂，比重来"); process.exit(3); }
if (a.run !== b.run) { console.error("[calibrate] 两次不是同一跑次，比重来"); process.exit(3); }

const out = {
  run: a.run,
  arm: a.arm,
  stage: a.stage,
  measured_at: new Date().toISOString(),
  S_before: a.S,
  S_after: b.S,
  metrics_before: a.metrics100,
  metrics_after: b.metrics100,
};
await writeFile(resolve(OUT), JSON.stringify(out, null, 2), "utf8");

const dS = Math.abs(b.S - a.S);
const worst = Object.keys(a.metrics100)
  .filter((k) => typeof b.metrics100?.[k] === "number" && k !== "S")
  .map((k) => ({ k, d: Math.abs(b.metrics100[k] - a.metrics100[k]) }))
  .sort((x, y) => y.d - x.d)[0];

console.log(`[calibrate] ${a.run}/${a.stage}: S ${a.S.toFixed(2)} -> ${b.S.toFixed(2)}  |ΔS|=${dS.toFixed(2)}（上限 3）`);
console.log(`[calibrate] 最大单项 ${worst?.k} |Δ|=${worst?.d.toFixed(1)}（上限 10）`);
console.log(`[calibrate] ${dS <= 3 && (worst?.d ?? 0) <= 10 ? "仪器稳定，可判闸" : "⚠ 仪器不稳定：禁止判闸，先修测量"}`);
console.log(`[out] ${resolve(OUT)}`);
