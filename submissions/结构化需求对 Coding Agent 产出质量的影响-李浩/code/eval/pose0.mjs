#!/usr/bin/env node
// pose0.mjs — 抓一帧带精确相机矩阵的画面，供 CPU 参考渲染器对齐使用。
// 产出: <out>/pose0.png（仅画布）、<out>/ui.png（整页含 UI）、<out>/pose0.json（矩阵与参数）

import { spawn } from "node:child_process";
import { mkdtemp, rm, mkdir, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { existsSync } from "node:fs";

const argv = process.argv.slice(2);
const arg = (n, d = null) => { const i = argv.indexOf(`--${n}`); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };

const URL_ = arg("url");
const OUT = resolve(arg("out", "probes/pose"));
const FOV = 50;
const DIST = 14;
const ELEV = 18;
const CENTER = [0, 0, 0];
const PORT = Number(arg("port", "9450"));

const CHROME = ["C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe"].find(existsSync);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const profile = await mkdtemp(join(tmpdir(), "pose-"));
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  "--window-size=1600,1000", "--hide-scrollbars", "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
  "--no-first-run", "--no-default-browser-check", "about:blank"], { stdio: "ignore" });

let wsUrl = null;
for (let i = 0; i < 80 && !wsUrl; i++) {
  try {
    const l = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
    wsUrl = l.find((t) => t.type === "page")?.webSocketDebuggerUrl;
  } catch { /* not up */ }
  if (!wsUrl) await sleep(250);
}
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let id = 1; const pend = new Map();
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.j(new Error(m.error.message)) : p.r(m.result); }
};
const send = (method, params = {}) => new Promise((r, j) => { const i = id++; pend.set(i, { r, j }); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (x) => {
  const r = await send("Runtime.evaluate", { expression: x, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};

await send("Runtime.enable"); await send("Page.enable");
await mkdir(OUT, { recursive: true });
await send("Page.navigate", { url: URL_ });
for (let i = 0; i < 120; i++) {
  const ok = await ev(`(()=>{const A=window.__APP__||window.__editor; if(!A) return false; const n=A.state?.layers?.size ?? A.LAYERS?.size ?? 0; return n>=2;})()`).catch(() => false);
  if (ok) break;
  await sleep(400);
}
await sleep(1500);

// 整页（含 UI），用于界面美观对比
const uiShot = await send("Page.captureScreenshot", { format: "png" });
await writeFile(join(OUT, "ui.png"), Buffer.from(uiShot.data, "base64"));

// 设定位姿并锁定：先 place，再压住控制器的 update，保证渲染用的就是这套矩阵
// --natural：不设位姿，直接用应用自己的取景（每臂各渲各的参考图，差异只来自渲染）
const NATURAL = argv.includes("--natural");
const meta = await ev(`(() => {
  const A = window.__APP__ || window.__editor;
  const cam = A.camera;
  ${NATURAL ? "" : `
  cam.fov = ${FOV}; cam.updateProjectionMatrix();
  cam.up.set(0, 1, 0);
  const C = new cam.position.constructor(${CENTER[0]}, ${CENTER[1]}, ${CENTER[2]});
  const R = ${DIST}, el = ${ELEV} * Math.PI / 180;
  const r = R * Math.cos(el);
  cam.position.set(C.x + r * Math.sin(0), C.y + R * Math.sin(el), C.z + r * Math.cos(0));
  cam.lookAt(C);
  if (A.controls) { A.controls.update = () => false; A.controls.enabled = false; }
  `}
  if (A.renderer && A.scene) { A.renderer.render(A.scene, cam); }
  else { window.dispatchEvent(new Event("resize")); }
  cam.updateMatrixWorld(true);
  cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
  const c = A.renderer ? A.renderer.domElement : document.querySelector("canvas");
  const rect = c.getBoundingClientRect();
  return {
    view: Array.from(cam.matrixWorldInverse.elements),
    proj: Array.from(cam.projectionMatrix.elements),
    fov: cam.fov, aspect: cam.aspect,
    bufferW: c.width, bufferH: c.height,
    cssW: rect.width, cssH: rect.height,
    rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height },
    camPos: cam.position.toArray(),
  };
})()`);
// 隐藏界面（面板叠在画布上，会污染对参考图的像素比较）
await ev(`(() => {
  const c = document.querySelector('canvas');
  if (!c) return;
  document.querySelectorAll('body *').forEach((el) => {
    if (el !== c && !el.contains(c)) el.style.visibility = 'hidden';
  });
  document.body.style.background = '#000';
})()`);

await sleep(900);

// 阻尼会让相机在读到矩阵之后继续漂移：截图前再读一次，尽量贴近真实帧
const live = await ev(`(() => {
  const A = window.__APP__ || window.__editor;
  const cam = A.camera;
  if (A.renderer && A.scene) A.renderer.render(A.scene, cam);
  cam.updateMatrixWorld(true);
  cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
  return {
    view: Array.from(cam.matrixWorldInverse.elements),
    proj: Array.from(cam.projectionMatrix.elements),
    fov: cam.fov, aspect: cam.aspect,
    camPos: cam.position.toArray(),
  };
})()`);
Object.assign(meta, live);

// 仅画布区域截图（clip），尺寸与 buffer 对齐
const clipShot = await send("Page.captureScreenshot", {
  format: "png",
  clip: { x: meta.rect.x, y: meta.rect.y, width: meta.rect.width, height: meta.rect.height, scale: 1 },
});
await writeFile(join(OUT, "pose0.png"), Buffer.from(clipShot.data, "base64"));
await writeFile(join(OUT, "pose0.json"), JSON.stringify(meta, null, 2), "utf8");

console.log(`[pose0] ${URL_}  cam=${meta.camPos.map((v) => v.toFixed(2))}  buffer=${meta.bufferW}x${meta.bufferH}  css=${Math.round(meta.cssW)}x${Math.round(meta.cssH)}`);

ws.close(); chrome.kill(); await sleep(250);
await rm(profile, { recursive: true, force: true }).catch(() => {});
