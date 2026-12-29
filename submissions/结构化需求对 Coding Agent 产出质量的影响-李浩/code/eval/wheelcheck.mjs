// wheelcheck.mjs — 分辨「滚轮没接上」还是「接了但不重绘」
import { spawn } from "node:child_process";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { existsSync } from "node:fs";

const URL_ = process.argv[2];
const PORT = Number(process.argv[3] || 9420);
const CHROME = ["C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe"].find(existsSync);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const profile = await mkdtemp(join(tmpdir(), "wc-"));
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  "--window-size=1600,1000", "--hide-scrollbars", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "about:blank"], { stdio: "ignore" });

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
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.j(new Error(m.error.message)) : p.r(m.result); } };
const send = (method, params = {}) => new Promise((r, j) => { const i = id++; pend.set(i, { r, j }); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (x) => { const r = await send("Runtime.evaluate", { expression: x, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text); return r.result.value; };

await send("Runtime.enable"); await send("Page.enable");
await send("Page.navigate", { url: URL_ });
for (let i = 0; i < 120; i++) {
  const ok = await ev(`(()=>{const A=window.__APP__||window.__editor; if(!A) return false; const n=A.state?.layers?.size ?? A.LAYERS?.size ?? 0; return n>=2;})()`).catch(() => false);
  if (ok) break;
  await sleep(400);
}
await sleep(800);

const before = await ev(`(()=>{const A=window.__APP__||window.__editor; return {hidden: document.hidden, vis: document.visibilityState, pos: A.camera.position.toArray()};})()`);
const rect = await ev(`(()=>{const c=document.querySelector('canvas'); const r=c.getBoundingClientRect(); return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);
for (let i = 0; i < 3; i++) { await send("Input.dispatchMouseEvent", { type: "mouseWheel", x: rect.x, y: rect.y, deltaX: 0, deltaY: Number(process.env.DY || -120) }); await sleep(200); }
await sleep(600);
const after = await ev(`(()=>{const A=window.__APP__||window.__editor; return {pos: A.camera.position.toArray()};})()`);

const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
console.log(JSON.stringify({
  url: URL_,
  hidden: before.hidden,
  visibilityState: before.vis,
  posBefore: before.pos.map((v) => +v.toFixed(3)),
  posAfter: after.pos.map((v) => +v.toFixed(3)),
  movedDistance: +dist(before.pos, after.pos).toFixed(3),
  verdict: dist(before.pos, after.pos) > 0.01 ? "滚轮生效（相机移动了）" : "滚轮未生效（相机没动）",
}, null, 2));

ws.close(); chrome.kill(); await sleep(200);
await rm(profile, { recursive: true, force: true }).catch(() => {});
