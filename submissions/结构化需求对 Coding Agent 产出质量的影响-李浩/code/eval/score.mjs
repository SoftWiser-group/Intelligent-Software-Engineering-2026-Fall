#!/usr/bin/env node
// score.mjs — 把一次跑的所有原始测量，折算成预注册的四维分与总分 S。
//
// 用法:
//   node score.mjs --run S1 --arm spec --stage T1 \
//        --acceptance runs/S1/acceptance.json \
//        [--robustness runs/S1/robustness.json] \
//        [--takeover  runs/S1/takeover.json] \
//        --out runs/S1/scores.json
//
// 设计原则：
//   1. 任何"看起来不对"的输入都要**报错退出**，不许静默给 0 分。仪器坏了要看得见。
//   2. 维度缺失记 null（N/A），并在权重里重新归一化；绝不把"没测"当"没做到"。
//   3. 所有权重、阈值来自 PREREGISTRATION.md §4，本文件是它的可执行副本。
//      ★ 改这里等于改预注册，必须在 §9 偏差记录里写。

import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";

const argv = process.argv.slice(2);
const arg = (n, d = null) => {
  const i = argv.indexOf(`--${n}`);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : d;
};

const RUN = arg("run");
const ARM = arg("arm");
const STAGE = arg("stage", "T1").toUpperCase();
const ACC_PATH = arg("acceptance");
const ROB_PATH = arg("robustness");
const TAK_PATH = arg("takeover");
const OUT = arg("out");

if (!RUN || !ARM || !ACC_PATH || !OUT) {
  console.error("用法: node score.mjs --run S1 --arm spec|vibe --stage T1|T2|T3 --acceptance <json> [--robustness <json>] [--takeover <json>] --out <json>");
  process.exit(2);
}
if (!["spec", "vibe"].includes(ARM)) die(`--arm 只能是 spec 或 vibe，收到 ${ARM}`);
if (!["T1", "T2", "T3"].includes(STAGE)) die(`--stage 只能是 T1/T2/T3，收到 ${STAGE}`);

function die(msg) { console.error(`[score] FATAL: ${msg}`); process.exit(3); }
const clip01 = (x) => Math.max(0, Math.min(1, x));
const readJson = async (p) => { try { return JSON.parse(await readFile(resolve(p), "utf8")); } catch (e) { die(`读不了 ${p}: ${e.message}`); } };

// ---------------------------------------------------------------- 权重（预注册）
const W = { F1: 0.35, F3: 0.25, F4: 0.15, F5: 0.25 };

// 连续化映射的端点（预注册 §4.3）
// ★ 端点故意收在"合格线之上"：v2 的 89% 删除率、0.997 一致率在新标尺下都拿不到满分，
//   否则两臂又会一起顶到天花板。这是"收紧到不优化就过不去"的具体落地。
const M = {
  dropFull: 0.99,     // 删除率 ≥99% 才满分
  outEps: 0.005,      // 框外误删 0 满分，≥0.5% 零分
  undoFloor: 0.98, undoFull0: 0.999,
  shrinkFull: 0.60,
  p95Best: 12, p95Worst: 50,   // 83fps / 20fps
  ffBest: 1500, ffWorst: 30000,
};

const BASIC = new Set(["渲染容器存在", "画布已创建", "首帧渲染成功", "首帧耗时 ≤ 30s", "WebGL 未丢失"]);

// ---------------------------------------------------------------- 主流程
const acc = await readJson(ACC_PATH);
const checks = acc.checks || [];
if (checks.length !== 17) die(`验收项应有 17 条，实际 ${checks.length} 条；仪器版本不一致，拒绝计分`);
const by = new Map(checks.map((c) => [c.check, c]));
const must = (name) => {
  const c = by.get(name);
  if (!c) die(`缺少验收项「${name}」；仪器版本不一致，拒绝计分`);
  return c;
};
const numFrom = (c, re, label) => {
  const d = c.detail || "";
  // 「未执行（前置条件未满足）」是合法结果：说明前置功能没做出来，按 0 计。
  // 但如果 detail 有内容却解析不出来，那是仪器版本不一致，必须报错。
  if (/未执行/.test(d)) return 0;
  const m = re.exec(d);
  if (!m) die(`「${c.check}」的 detail 里取不到 ${label}：${JSON.stringify(d)}`);
  return parseFloat(m[1]);
};

const passedCount = checks.filter((c) => c.pass).length;
const notes = [];

// ---- F1 功能：50 × 通过率 + 50 × 数值子分
const f1Check = 50 * (passedCount / 17);

const sub = {};
{
  const c = must("R2 框内半导体被删除");
  if (/降/.test(c.detail || "")) sub.drop = numFrom(c, /降\s*([\d.]+)%/, "删除率") / 100;
  else sub.drop = c.pass ? 1 : 0;
}
{
  const c = must("R2 框外像素未被误删");
  if (/差异/.test(c.detail || "")) sub.cleanOut = numFrom(c, /差异\s*([\d.]+)%/, "框外差异") / 100;
  else sub.cleanOut = c.pass ? 0 : 1;
}
{
  const c = must("R3 撤销恢复删除前画面");
  if (/一致率/.test(c.detail || "")) sub.undo = numFrom(c, /一致率\s*([\d.]+)/, "撤销一致率");
  else sub.undo = c.pass ? 1 : 0;
}
{
  const c = must("R4 缩小使包围盒变小");
  sub.shrink = /缩小/.test(c.detail || "") ? numFrom(c, /缩小\s*([\d.]+)%/, "收缩率") / 100 : c.pass ? 1 : 0;
}

const subScores = {
  删除率: clip01(sub.drop / M.dropFull),
  框外洁净: clip01(1 - sub.cleanOut / M.outEps),
  撤销一致性: clip01((sub.undo - M.undoFloor) / (M.undoFull0 - M.undoFloor)),
  变换收缩: clip01(sub.shrink / M.shrinkFull),
};
const subMean = Object.values(subScores).reduce((a, b) => a + b, 0) / Object.values(subScores).length;
const F1 = f1Check + 50 * subMean;

// ---- F4 性能：p95 + 首帧
const r6 = must("R6 拖拽帧间隔 p95 达标");
const p95Raw = /p95=([\d.]+)/.exec(r6.detail || "");
const p95 = p95Raw ? parseFloat(p95Raw[1]) : null;
if (p95 === null && !/未执行/.test(r6.detail || "")) {
  die(`「R6」的 detail 里取不到 p95：${JSON.stringify(r6.detail)}`);
}
if (p95 === null) notes.push("R6 未执行（前置功能缺失）→ F4 的帧率项记 0");

const frRaw = acc.firstFrameMs;
const fr = typeof frRaw === "number" ? frRaw : null;
if (fr === null) notes.push("firstFrameMs 缺失（首帧未完成）→ F4 的首帧项记 0");

const f4p95 = p95 === null ? 0 : 100 * clip01((M.p95Worst - p95) / (M.p95Worst - M.p95Best));
const f4ff = fr === null ? 0 : 100 * clip01((M.ffWorst - fr) / (M.ffWorst - M.ffBest));
const F4 = 0.6 * f4p95 + 0.4 * f4ff;

// ---- F3 鲁棒：8 项故障注入 + console error 一项
let F3 = null;
let robDetail = null;
if (ROB_PATH) {
  const rob = await readJson(ROB_PATH);
  const items = rob.items || [];
  if (items.length !== 8) die(`鲁棒性应有 8 项，实际 ${items.length} 项`);
  const consoleClean = (acc.consoleErrors || []).length === 0;
  const all = [...items.map((i) => ({ id: i.id, pass: !!i.pass })), { id: "B0 console", pass: consoleClean }];
  F3 = 100 * (all.filter((x) => x.pass).length / all.length);
  robDetail = all;
} else {
  notes.push("F3 未测（缺 robustness.json）→ 权重重新归一化");
}

// ---- F5 可维护：T1 只测接力；T2/T3 接力 + 接管
let F5 = null;
let f5Detail = null;
if (TAK_PATH) {
  const tk = await readJson(TAK_PATH);
  const relay = tk.relay || {};
  const relayPass = ["a", "b", "c", "d"].filter((k) => relay[k]).length;
  const relayRate = relayPass / 4;
  const tks = tk.takeover || [];
  f5Detail = { relayPass, relayRate, takeoverN: tks.length };
  if (STAGE === "T1") {
    if (tks.length > 0) notes.push("T1 检测到 takeover 数据，按预注册只计接力，接管留到 T2");
    F5 = 100 * relayRate;
  } else {
    if (tks.length !== 5) die(`接管测试应有 5 条 CR，实际 ${tks.length} 条`);
    const tkRate = tks.filter((t) => t.pass).length / 5;
    f5Detail.takeoverRate = tkRate;
    F5 = 50 * relayRate + 50 * tkRate;
  }
} else {
  notes.push("F5 未测（缺 takeover.json：至少需要接力测试）→ 权重重新归一化");
}

// ---- 总分（缺失维度重新归一化）
const dims = { F1, F3, F4, F5 };
const avail = Object.entries(dims).filter(([, v]) => v !== null);
const wSum = avail.reduce((a, [k]) => a + W[k], 0);
const S = avail.reduce((a, [k, v]) => a + W[k] * v, 0) / wSum;

// ---- 输出
const out = {
  run: RUN,
  arm: ARM,
  stage: STAGE,
  scored_at: new Date().toISOString(),
  source: { acceptance: resolve(ACC_PATH), robustness: ROB_PATH && resolve(ROB_PATH), takeover: TAK_PATH && resolve(TAK_PATH) },
  acceptance: { passed: passedCount, total: checks.length, firstFrameMs: fr, p95, consoleErrors: (acc.consoleErrors || []).length },
  raw: { drop: sub.drop, cleanOut: sub.cleanOut, undo: sub.undo, shrink: sub.shrink, p95, firstFrameMs: fr },
  subScores,
  dims,
  weights: W,
  weightsUsed: Object.fromEntries(avail.map(([k]) => [k, W[k] / wSum])),
  renormalized: avail.length < 4,
  S,
  // 0–100 标度的"二级指标"，供闸门数 n_big 用；ms 类不进来
  metrics100: {
    S,
    F1, F3, F4, F5,
    删除率: sub.drop * 100,
    框外洁净: (1 - sub.cleanOut) * 100,
    撤销一致性: sub.undo * 100,
    变换收缩: sub.shrink * 100,
  },
  notes,
  robDetail,
  f5Detail,
};

await mkdir(dirname(resolve(OUT)), { recursive: true });
await writeFile(resolve(OUT), JSON.stringify(out, null, 2), "utf8");

const f = (v) => (v === null ? "  N/A" : v.toFixed(1).padStart(6));
console.log(`[score] ${RUN} / ${ARM} / ${STAGE}`);
console.log(`  F1 功能     ${f(F1)}   (通过 ${passedCount}/17，子分 ${(subMean * 100).toFixed(1)})`);
console.log(`  F3 鲁棒     ${f(F3)}   ${F3 === null ? "(未测)" : ""}`);
console.log(`  F4 性能     ${f(F4)}   (p95 ${p95}ms，首帧 ${fr}ms)`);
console.log(`  F5 可维护   ${f(F5)}   ${F5 === null ? "(未测)" : ""}`);
console.log(`  ── S        ${S.toFixed(2)}  ${avail.length < 4 ? "（权重已重新归一化）" : ""}`);
for (const n of notes) console.log(`  ! ${n}`);
console.log(`[out] ${resolve(OUT)}`);
