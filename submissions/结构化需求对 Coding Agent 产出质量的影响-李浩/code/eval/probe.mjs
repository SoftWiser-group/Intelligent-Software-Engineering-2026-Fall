#!/usr/bin/env node
// probe.mjs — 三条探针：同机位对比 / 遮挡一致性 / 相机控制
//
// 用法:
//   node probe.mjs --url http://127.0.0.1:5173/ --out probes/S1 --tag spec
//
// 产出（PNG + stats.json）:
//   pose0.png        给定相机位姿
//   strip-0..7.png   同距离下绕 Y 轴每 3° 一帧（遮挡一致性）
//   wheel-in.png     滚轮向内 3 次
//   wheel-out.png    滚轮向外 3 次
//   pan.png          右键拖拽平移
//
// 说明：两臂都暴露了 window.__APP__（spec）或 window.__editor__（vibe），
// 其中都有 camera，所以可以强制同一机位、同一 fov，做出可对齐的对比图。

import { spawn } from "node:child_process";
import { mkdtemp, rm, mkdir, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const argv = process.argv.slice(2);
const arg = (n, d = null) => { const i = argv.indexOf(`--${n}`); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };

const URL_ = arg("url");
const OUT = resolve(arg("out", "probes/out"));
const TAG = arg("tag", "arm");
const FOV = Number(arg("fov", "50"));
const DIST = Number(arg("dist", "14"));
const ELEV = Number(arg("elev", "18"));     // 俯角（度）
const CENTER = (arg("center", "0,0,0")).split(",").map(Number);
const PORT = Number(arg("port", "9400"));

if (!URL_) { console.error("用法: node probe.mjs --url <url> --out <dir> --tag <name>"); process.exit(2); }

const CHROME = [
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
].find((p) => existsSync(p));
if (!CHROME) { console.error("找不到 Chrome"); process.exit(3); }

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const profile = await mkdtemp(join(tmpdir(), "cdp-probe-"));
const chrome = spawn(CHROME, [
  "--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  "--window-size=1600,1000", "--hide-scrollbars", "--enable-unsafe-swiftshader",
  "--use-angle=swiftshader", "--no-first-run", "--no-default-browser-check",
  "--disable-gpu-sandbox", "about:blank",
], { stdio: "ignore" });

async function wsUrl() {
  for (let i = 0; i < 80; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const p = list.find((t) => t.type === "page");
      if (p?.webSocketDebuggerUrl) return p.webSocketDebuggerUrl;
    } catch { /* not up */ }
    await sleep(250);
  }
  throw new Error("CDP 没起来");
}

const ws = new WebSocket(await wsUrl());
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let id = 1;
const pending = new Map();
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) {
    const { resolve: r, reject } = pending.get(m.id); pending.delete(m.id);
    m.error ? reject(new Error(m.error.message)) : r(m.result);
  }
};
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const i = id++; pending.set(i, { resolve, reject });
  ws.send(JSON.stringify({ id: i, method, params }));
});
const ev = async (expression) => {
  const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};

const shot = async (name) => {
  await sleep(450);
  const s = await send("Page.captureScreenshot", { format: "png" });
  await writeFile(join(OUT, `${name}.png`), Buffer.from(s.data, "base64"));
};

await send("Runtime.enable");
await send("Page.enable");
await mkdir(OUT, { recursive: true });
await send("Page.navigate", { url: URL_ });

// 等两图层就位
const t0 = Date.now();
let ready = false;
while (Date.now() - t0 < 90000) {
  try {
    ready = await ev(`(() => {
      const A = window.__APP__ || window.__editor;
      if (!A) return false;
      const n = A.state?.layers?.size ?? A.LAYERS?.size ?? 0;
      return n >= 2;
    })()`);
    if (ready) break;
  } catch { /* 页面还没加载完 */ }
  await sleep(400);
}
if (!ready) { console.error("[probe] 90s 内没等到两图层载入"); }
await sleep(1200);

// 统一：隐藏 UI，只留画布
await ev(`(() => {
  const c = document.querySelector('canvas');
  if (!c) return;
  document.querySelectorAll('body *').forEach((el) => {
    if (el !== c && !el.contains(c)) el.style.visibility = 'hidden';
  });
  document.body.style.background = '#0b0d12';
})()`);

// 统一相机参数
const info = await ev(`(() => {
  const A = window.__APP__ || window.__editor;
  const cam = A.camera;
  cam.fov = ${FOV}; cam.updateProjectionMatrix();
  cam.up.set(0, 1, 0);
  const C = new cam.position.constructor(${CENTER[0]}, ${CENTER[1]}, ${CENTER[2]});
  const R = ${DIST}, el = ${ELEV} * Math.PI / 180;
  const place = (deg) => {
    const a = deg * Math.PI / 180;
    const r = R * Math.cos(el);
    cam.position.set(C.x + r * Math.sin(a), C.y + R * Math.sin(el), C.z + r * Math.cos(a));
    if (A.controls && A.controls.target) { A.controls.target.copy(C); A.controls.update(); }
    else cam.lookAt(C);
  };
  const render = () => {
    if (A.renderer && A.scene) { A.renderer.render(A.scene, cam); return "direct"; }
    window.dispatchEvent(new Event("resize"));
    return "resize";
  };
  window.__PROBE__ = { place, render, cam, A };
  place(0); render();
  return { fov: cam.fov, pos: cam.position.toArray(), how: A.renderer ? "renderer" : "resize", hasControls: !!(A.controls && A.controls.target) };
})()`);
console.log(`[probe] ${TAG} 就绪：fov=${info.fov} pos=[${info.pos.map((v) => v.toFixed(1))}] 渲染方式=${info.how}`);

// 1) 基准机位
await shot("pose0");

// 2) 遮挡一致性：绕 Y 每 3° 一帧
for (let i = 1; i <= 7; i++) {
  await ev(`(() => { window.__PROBE__.place(${i * 3}); window.__PROBE__.render(); })()`);
  await shot(`strip-${i}`);
}

// 3) 相机控制：滚轮
const rect = await ev(`(() => { const c = document.querySelector('canvas'); const r = c.getBoundingClientRect(); return {x: r.x + r.width/2, y: r.y + r.height/2}; })()`);
const wheel = async (dy, n) => {
  for (let i = 0; i < n; i++) {
    await send("Input.dispatchMouseEvent", { type: "mouseWheel", x: rect.x, y: rect.y, deltaX: 0, deltaY: dy, modifiers: 0 });
    await sleep(180);
  }
};
await ev(`(() => { window.__PROBE__.place(0); window.__PROBE__.render(); })()`);
await shot("cam-before");
await wheel(-120, 3);
await shot("wheel-in");
await ev(`(() => { window.__PROBE__.place(0); window.__PROBE__.render(); })()`);
await wheel(120, 3);
await shot("wheel-out");

// 4) 相机控制：右键拖拽平移
await ev(`(() => { window.__PROBE__.place(0); window.__PROBE__.render(); })()`);
await sleep(300);
await send("Input.dispatchMouseEvent", { type: "mousePressed", x: rect.x, y: rect.y, button: "right", clickCount: 1, buttons: 2 });
for (let i = 1; i <= 8; i++) {
  await send("Input.dispatchMouseEvent", {
    type: "mouseMoved", x: rect.x + i * 12, y: rect.y + i * 6, button: "right", buttons: 2,
  });
  await sleep(40);
}
await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: rect.x + 96, y: rect.y + 48, button: "right", buttons: 0 });
await shot("pan");

const stats = await ev(`(() => {
  const A = window.__APP__ || window.__editor;
  const cam = A.camera;
  return { camPos: cam.position.toArray().map(v => +v.toFixed(2)), fov: cam.fov };
})()`);

await mkdir(OUT, { recursive: true });
await writeFile(join(OUT, "stats.json"), JSON.stringify({ tag: TAG, url: URL_, center: CENTER, dist: DIST, elev: ELEV, fov: FOV, ...stats }, null, 2), "utf8");
console.log(`[probe] ${TAG} 完成 -> ${OUT}`);

ws.close();
try { chrome.kill(); } catch { /* ignore */ }
await sleep(300);
await rm(profile, { recursive: true, force: true }).catch(() => {});
