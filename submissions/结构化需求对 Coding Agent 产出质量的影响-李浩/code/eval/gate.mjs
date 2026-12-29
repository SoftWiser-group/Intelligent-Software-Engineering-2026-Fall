#!/usr/bin/env node
// gate.mjs — 执行预注册的中止闸门 G1（PREREGISTRATION.md §5）。
//
// 用法:
//   node gate.mjs --spec runs/S1/scores.json --vibe runs/V1/scores.json \
//                 [--calibration runs/S1/calibration.json] \
//                 [--out runs/GATE-T1.md] [--json runs/GATE-T1.json]
//
// 三个前置条件（P1/P2/P3）任一不满足 → 判 BLOCKED，**不许**下结论。
// 前置全过 → 按 (Δ ≥ 8) AND (n_big ≥ 2) 判 CONTINUE / ABORT。
//
// 这个文件是"中止"这件事的唯一裁判。改阈值 = 改预注册 = 必须在 §9 记偏差。

import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";

const argv = process.argv.slice(2);
const arg = (n, d = null) => { const i = argv.indexOf(`--${n}`); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };

// ---- 预注册常量
const DELTA_MIN = 8;      // 总分差阈值（100 分制）
const METRIC_MIN = 15;    // 二级指标差阈值
const N_BIG_MIN = 2;      // 需要多少个二级指标越过阈值
const CAL_S_MAX = 3;      // 仪器稳定性：总分复测差上界
const CAL_M_MAX = 10;     // 仪器稳定性：单个二级指标复测差上界

const SPEC_P = arg("spec"), VIBE_P = arg("vibe");
const CAL_P = arg("calibration");
const OUT_MD = arg("out"), OUT_JSON = arg("json");

if (!SPEC_P || !VIBE_P) {
  console.error("用法: node gate.mjs --spec <scores.json> --vibe <scores.json> [--calibration <json>] [--out <md>] [--json <json>]");
  process.exit(2);
}

const readJson = async (p) => {
  try { return JSON.parse(await readFile(resolve(p), "utf8")); }
  catch (e) { console.error(`[gate] FATAL: 读不了 ${p}: ${e.message}`); process.exit(3); }
};

const spec = await readJson(SPEC_P);
const vibe = await readJson(VIBE_P);

if (spec.arm !== "spec") die(`--spec 传的不是 spec 臂（arm=${spec.arm}）`);
if (vibe.arm !== "vibe") die(`--vibe 传的不是 vibe 臂（arm=${vibe.arm}）`);
if (spec.stage !== vibe.stage) die(`两臂不在同一检查点（${spec.stage} vs ${vibe.stage}）`);

function die(m) { console.error(`[gate] FATAL: ${m}`); process.exit(3); }

// ---------------------------------------------------------------- 前置条件
const blocked = [];

// P1 仪器稳定性
let cal = null;
let calData = null;
if (CAL_P) {
  try { calData = JSON.parse(await readFile(resolve(CAL_P), "utf8")); }
  catch { blocked.push(`P1 未验证：读不了 calibration.json（${CAL_P}）`); }
}
if (calData) {
  const c = calData;
  const dS = Math.abs((c.S_after ?? 0) - (c.S_before ?? 0));
  const perMetric = [];
  for (const k of Object.keys(c.metrics_before || {})) {
    if (typeof c.metrics_after?.[k] !== "number") continue;
    perMetric.push({ key: k, delta: Math.abs(c.metrics_after[k] - c.metrics_before[k]) });
  }
  const worst = perMetric.sort((a, b) => b.delta - a.delta)[0] || { key: "-", delta: 0 };
  cal = { dS, worst, ok: dS <= CAL_S_MAX && worst.delta <= CAL_M_MAX };
  if (!cal.ok) blocked.push(`P1 仪器不稳定：同 commit 复测 ΔS=${dS.toFixed(2)}（上限 ${CAL_S_MAX}），最大单项 ${worst.key}=${worst.delta.toFixed(1)}（上限 ${CAL_M_MAX}）`);
} else {
  cal = { ok: null, note: "未提供 calibration.json；P1 视为未验证" };
  if (CAL_P) { /* 已在上面记过 BLOCKED（文件存在但读不了） */ }
  else blocked.push("P1 未验证：缺 calibration.json（同一 commit 连测两遍的复测数据）");
}

// P2 判据可达（地板/天花板都会让闸门失效）
const sSpec = spec.S, sVibe = vibe.S;
if (!(sSpec > 0 && sSpec < 100)) blocked.push(`P2 判据不可达：spec 臂 S=${sSpec.toFixed(2)}（需在 (0,100) 开区间内）`);
if (!(sVibe > 0 && sVibe < 100)) blocked.push(`P2 判据不可达：vibe 臂 S=${sVibe.toFixed(2)}（需在 (0,100) 开区间内）`);

// P3 跑次有效性
for (const [label, s] of [["spec", spec], ["vibe", vibe]]) {
  if (s.invalid) blocked.push(`P3 ${label} 跑次标为 INVALID（${s.invalid}）`);
  if (s.renormalized) blocked.push(`P3 ${label} 有维度未测导致权重重新归一化：两臂权重不同，总分不可直接相减`);
}

// ---------------------------------------------------------------- 差异计算
const SKIP = new Set(["S"]);
const rows = [];
const keys = new Set([...Object.keys(spec.metrics100 || {}), ...Object.keys(vibe.metrics100 || {})]);
for (const k of keys) {
  if (SKIP.has(k)) continue;
  const a = spec.metrics100?.[k], b = vibe.metrics100?.[k];
  if (typeof a !== "number" || typeof b !== "number") { rows.push({ key: k, spec: a ?? null, vibe: b ?? null, delta: null, big: false }); continue; }
  rows.push({ key: k, spec: a, vibe: b, delta: Math.abs(a - b), big: Math.abs(a - b) >= METRIC_MIN });
}
rows.sort((x, y) => (y.delta ?? -1) - (x.delta ?? -1));

const delta = Math.abs(sSpec - sVibe);
const nBig = rows.filter((r) => r.big).length;

// ---------------------------------------------------------------- 判定
let verdict, reason;
if (blocked.length) {
  verdict = "BLOCKED";
  reason = "前置条件未满足，不得判定";
} else if (delta >= DELTA_MIN && nBig >= N_BIG_MIN) {
  verdict = "CONTINUE";
  reason = `Δ=${delta.toFixed(2)} ≥ ${DELTA_MIN} 且 ${nBig} 个二级指标越线 ≥ ${METRIC_MIN} → 有信号，进 T2`;
} else if (delta >= DELTA_MIN) {
  verdict = "ABORT";
  reason = `Δ=${delta.toFixed(2)} ≥ ${DELTA_MIN}，但只有 ${nBig} 个二级指标越线（需 ≥ ${N_BIG_MIN}）→ 差异集中单点，判为噪声`;
} else {
  verdict = "ABORT";
  reason = `Δ=${delta.toFixed(2)} < ${DELTA_MIN} → 无可观测差异，按预注册中止`;
}

// ---------------------------------------------------------------- 输出
const result = {
  generated_at: new Date().toISOString(),
  threshold: { DELTA_MIN, METRIC_MIN, N_BIG_MIN, CAL_S_MAX, CAL_M_MAX },
  arms: { spec: { run: spec.run, S: sSpec, dims: spec.dims }, vibe: { run: vibe.run, S: sVibe, dims: vibe.dims } },
  delta, nBig,
  rows,
  calibration: cal,
  blocked,
  verdict,
  reason,
};

if (OUT_JSON) { await mkdir(dirname(resolve(OUT_JSON)), { recursive: true }); await writeFile(resolve(OUT_JSON), JSON.stringify(result, null, 2), "utf8"); }

const md = [];
const f2 = (v) => (v === null || v === undefined ? "N/A" : Number(v).toFixed(1));
md.push(`# 闸门 G1 判定报告`);
md.push("");
md.push(`> 生成时间：${result.generated_at}`);
md.push(`> 阈值（预注册）：Δ ≥ ${DELTA_MIN}，二级指标 ≥ ${METRIC_MIN} 的个数 ≥ ${N_BIG_MIN}`);
md.push("");
md.push(`## 结论：**${verdict}**`);
md.push("");
md.push(reason);
md.push("");
md.push(`## 前置条件`);
md.push("");
md.push(`| 条件 | 结果 | 备注 |`);
md.push(`|---|---|---|`);
md.push(`| P1 仪器稳定性 | ${cal.ok === null ? "未验证" : cal.ok ? "PASS" : "FAIL"} | ΔS=${cal.dS !== undefined ? cal.dS.toFixed(2) : "—"}，最大单项 ${cal.worst?.key ?? "—"}=${cal.worst ? cal.worst.delta.toFixed(1) : "—"} |`);
md.push(`| P2 判据可达 | ${sSpec > 0 && sSpec < 100 && sVibe > 0 && sVibe < 100 ? "PASS" : "FAIL"} | spec ${f2(sSpec)} / vibe ${f2(sVibe)} |`);
md.push(`| P3 跑次有效 | ${blocked.filter((b) => b.startsWith("P3")).length ? "FAIL" : "PASS"} | |`);
md.push("");
md.push(`## 分维度`);
md.push("");
md.push(`| 维度 | spec | vibe | Δ | 越线 |`);
md.push(`|---|---|---|---|---|`);
for (const d of ["F1", "F3", "F4", "F5"]) {
  const a = spec.dims?.[d] ?? null, b = vibe.dims?.[d] ?? null;
  const dd = a !== null && b !== null ? Math.abs(a - b) : null;
  md.push(`| ${d} | ${f2(a)} | ${f2(b)} | ${dd === null ? "N/A" : f2(dd)} | ${dd !== null && dd >= METRIC_MIN ? "★" : ""} |`);
}
md.push(`| **S** | **${f2(sSpec)}** | **${f2(sVibe)}** | **${f2(delta)}** | ${delta >= DELTA_MIN ? "★" : ""} |`);
md.push("");
md.push(`## 全部二级指标（按 Δ 降序）`);
md.push("");
md.push(`| 指标 | spec | vibe | Δ | 越线（≥${METRIC_MIN}） |`);
md.push(`|---|---|---|---|---|`);
for (const r of rows) md.push(`| ${r.key} | ${f2(r.spec)} | ${f2(r.vibe)} | ${r.delta === null ? "N/A" : f2(r.delta)} | ${r.big ? "★" : ""} |`);
md.push("");
if (blocked.length) {
  md.push(`## 阻塞项`);
  md.push("");
  for (const b of blocked) md.push(`- ${b}`);
  md.push("");
  md.push(`> 阻塞 ≠ 中止。先把仪器修好、补测缺失维度，再重新判闸。**不要**因为"反正没看出差异"就直接中止。`);
  md.push("");
}
md.push(`## 记录`);
md.push("");
md.push(`判闸后把本文件追加到 \`runs/\` 并提交；若 verdict=ABORT，立即执行 PREREGISTRATION §10 的中止交付。`);

if (OUT_MD) { await mkdir(dirname(resolve(OUT_MD)), { recursive: true }); await writeFile(resolve(OUT_MD), md.join("\n"), "utf8"); }

console.log(md.join("\n"));
console.log("");
console.log(`[gate] verdict=${verdict}`);
process.exitCode = verdict === "CONTINUE" ? 0 : verdict === "ABORT" ? 1 : 2;
